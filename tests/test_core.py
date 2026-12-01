"""Automated tests for Service Chaperone's core monitoring slice.

Run with:
    pytest
"""

from pathlib import Path
import tempfile
import unittest

from service_chaperone.config import ConfigError, load_config
from service_chaperone.connectivity import is_loopback_monitor
from service_chaperone.engine import Engine
from service_chaperone.models import CheckResult, Monitor, ServiceState
from service_chaperone.notify import Notifier

REPO_ROOT = Path(__file__).resolve().parent.parent


class _FakeConnectivity:
    def __init__(self, online: bool = True, label: str = "1.1.1.1:443, 8.8.8.8:443"):
        self.online = online
        self.hosts_label = label
        self.calls = 0

    def is_online(self) -> bool:
        self.calls += 1
        return self.online


class _FakeApprise:
    def __init__(self, notify_result: bool = True):
        self.added: list[str] = []
        self.sent: list[dict] = []
        self.notify_result = notify_result

    def add(self, url: str) -> bool:
        self.added.append(url)
        return True

    def notify(self, *, title: str, body: str, notify_type=None) -> bool:
        self.sent.append({"title": title, "body": body, "notify_type": notify_type})
        return self.notify_result


class EngineCoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.site_a = Monitor(
            name="Site A",
            type="website",
            url="https://example.com",
            interval=60,
            timeout=5,
            retries=2,
        )
        self.site_b = Monitor(
            name="Site B",
            type="port",
            host="1.1.1.1",
            port=443,
            interval=60,
            timeout=5,
            retries=1,
        )
        self.ok = CheckResult(ok=True, response_ms=20.0)
        self.fail_res = CheckResult(ok=False, error="timeout")

    def test_retries_and_single_alert_per_transition(self) -> None:
        events: list[tuple[str, ServiceState]] = []
        engine = Engine([self.site_a], on_change=lambda m, s: events.append((m.name, s)))

        # Healthy startup is silent.
        engine.handle_result(self.site_a, self.ok)
        self.assertEqual(events, [])

        # Two failures (<= retries=2) do not trigger DOWN, and a success resets the counter.
        engine.handle_result(self.site_a, self.fail_res)
        engine.handle_result(self.site_a, self.fail_res)
        engine.handle_result(self.site_a, self.ok)
        self.assertEqual(events, [])

        # Three consecutive failures (retries + 1) trigger exactly one DOWN alert.
        for _ in range(5):
            engine.handle_result(self.site_a, self.fail_res)
        self.assertEqual(events, [("Site A", ServiceState.DOWN)])

        # Recovery triggers exactly one UP alert; further successes are silent.
        engine.handle_result(self.site_a, self.ok)
        engine.handle_result(self.site_a, self.ok)
        self.assertEqual(
            events,
            [("Site A", ServiceState.DOWN), ("Site A", ServiceState.UP)],
        )

    def test_monitors_track_state_independently(self) -> None:
        events: list[tuple[str, ServiceState]] = []
        engine = Engine(
            [self.site_a, self.site_b],
            on_change=lambda m, s: events.append((m.name, s)),
        )

        # Site B has retries=1 (2 failures -> DOWN); Site A stays healthy.
        engine.handle_result(self.site_a, self.ok)
        engine.handle_result(self.site_b, self.fail_res)
        engine.handle_result(self.site_b, self.fail_res)
        self.assertEqual(events, [("Site B", ServiceState.DOWN)])

    def test_offline_suppresses_down_alerts_and_resets_counts_on_restore(self) -> None:
        events: list[tuple[str, ServiceState]] = []
        offline_notices: list[str] = []
        conn = _FakeConnectivity(online=False)
        engine = Engine(
            [self.site_a],
            on_change=lambda m, s: events.append((m.name, s)),
            connectivity=conn,
            on_offline=lambda hosts: offline_notices.append(hosts),
        )

        # Failing while offline triggers 0 DOWN alerts and exactly 1 offline notice.
        for _ in range(4):
            engine.handle_result(self.site_a, self.fail_res)
        self.assertEqual(events, [])
        self.assertEqual(offline_notices, ["1.1.1.1:443, 8.8.8.8:443"])

        # Connectivity returns: failure counts reset to 0, so a real outage needs 3 fresh failures.
        conn.online = True
        engine.handle_result(self.site_a, self.fail_res)
        engine.handle_result(self.site_a, self.fail_res)
        self.assertEqual(events, [])
        engine.handle_result(self.site_a, self.fail_res)
        self.assertEqual(events, [("Site A", ServiceState.DOWN)])

    def test_loopback_monitors_never_trigger_self_check(self) -> None:
        local_port = Monitor(
            name="Local port",
            type="port",
            host="127.0.0.1",
            port=8000,
            interval=60,
            timeout=5,
            retries=1,
        )
        self.assertTrue(is_loopback_monitor(local_port))

        events: list[tuple[str, ServiceState]] = []
        offline_notices: list[str] = []
        conn = _FakeConnectivity(online=False)
        engine = Engine(
            [local_port],
            on_change=lambda m, s: events.append((m.name, s)),
            connectivity=conn,
            on_offline=lambda hosts: offline_notices.append(hosts),
        )

        engine.handle_result(local_port, self.fail_res)
        engine.handle_result(local_port, self.fail_res)
        self.assertEqual(events, [("Local port", ServiceState.DOWN)])
        self.assertEqual(offline_notices, [])
        self.assertEqual(conn.calls, 0)


class ConfigAndNotifierTests(unittest.TestCase):
    def test_example_config_loads_cleanly(self) -> None:
        config = load_config(REPO_ROOT / "config.example.toml")
        self.assertEqual(len(config.monitors), 3)
        self.assertEqual(config.notify, ())

    def test_invalid_notify_url_fails_fast_without_leaking_secrets(self) -> None:
        secret_pass = "s3cr3tpass"
        secret_token = "tok_987654321"
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "bad.toml"
            cfg.write_text(
                f'notify = ["bogusscheme://alice:{secret_pass}@example.com/{secret_token}"]\n'
                '[[monitor]]\nname = "Site"\ntype = "website"\nurl = "https://example.com"\n'
            )
            with self.assertRaises(ConfigError) as ctx:
                load_config(cfg)

        msg = str(ctx.exception)
        self.assertIn("Apprise could not parse", msg)
        self.assertNotIn(secret_pass, msg)
        self.assertNotIn(secret_token, msg)

    def test_notifier_delivers_to_desktop_and_apprise(self) -> None:
        fake_apprise = _FakeApprise()
        desktop_calls: list[tuple[str, str, bool]] = []
        notifier = Notifier(
            urls=("mailto://alice:s3cr3tpass@example.com",),
            apprise_client=fake_apprise,
            desktop_deliver=lambda title, body, urgent: desktop_calls.append((title, body, urgent)) or True,
        )

        self.assertTrue(notifier.notify("My site", ServiceState.DOWN))
        self.assertEqual(len(desktop_calls), 1)
        self.assertEqual(len(fake_apprise.sent), 1)
        self.assertIn("DOWN", fake_apprise.sent[0]["title"])