# Roadmap

Where Service Chaperone goes beyond December (`v0.1-launch`). Everything here is open for contributors to pick up—most of these items are sized so a joiner can build one clean piece without renegotiating the core.

Each item says how sure it is:

- **Planned:** the next things to build, in roughly this order, if nobody else gets there first.
- **Wanted:** worth doing, with no fixed schedule.
- **Dream:** an idea with no promise attached.

Open items are tracked under the [`roadmap`](https://github.com/hackingerror404/ServiceChaperone/issues?q=is%3Aissue+is%3Aopen+label%3Aroadmap) and [`good first issue`](https://github.com/hackingerror404/ServiceChaperone/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) labels. To claim one, comment on the issue and follow [docs/onboarding.md](onboarding.md) and [CONTRIBUTING.md](../CONTRIBUTING.md).

## What the `v0.1` foundation already supports

Service Chaperone `v0.1` watches websites, HTTP/HTTPS proxies, and TCP ports on per-monitor schedules, waits out transient failures before alerting, suppresses false alarms when your own internet drops, sends alerts via desktop notifications (`notify-send`) and email/chat webhooks (Apprise `notify = [...]`), and runs as a systemd user service installed with `pipx`.

The codebase cleanly separates:
* **Check runners** (`src/service_chaperone/checks/`) — adding a new check type means adding a small runner module and a config schema branch, without changing the scheduler or notifier.
* **Configuration** (`src/service_chaperone/config.py`) — returns a top-level `Config` dataclass, so new global settings (like custom self-check hosts) slot in cleanly.
* **State & alerts** (`engine.py`, `notify.py`) — decoupled via callbacks, making it straightforward to add persistence or new CLI commands on top.

What the foundation does **not** have yet: a database (state is in-memory only), a status viewer, or a bot-gateway client. Items below note where those foundations are needed first.

## Best places for a joiner to start first

Before tackling a major feature, these small tasks let you ship a PR in 1–3 hours:

1. **Add `service-chaperone check-config`** ([Issue #27](https://github.com/hackingerror404/ServiceChaperone/issues/27)) — validate `config.toml` from the CLI and exit `0`/`1` without starting monitoring.
2. **Make connectivity self-check hosts configurable** — replace the hardcoded `1.1.1.1:443` / `8.8.8.8:443` pair with an optional top-level config setting.
3. **Migrate remaining `dev/try_*.py` checks into `tests/` (`pytest`)** — expand the automated suite beyond `tests/test_core.py`.
4. **Add SOCKS proxy support (`socks5://`)** — add `httpx[socks]` support and lift the startup restriction in `config.py`.

## Next (planned, in this order)

### 1. Remember state and history in SQLite
Persist each monitor's state and check history in a single SQLite file and reload it on startup so restarts stop repeating `DOWN` alerts for services that were already down.
* **Why it matters:** fixes `v0.1`'s biggest known limitation and provides the shared store required by items 4 and 5.
* **Where to start:** see the data model in [docs/design.md](design.md) §5 and hook into `Engine.handle_result()`.
* **Good for:** someone comfortable with SQLite or SQLAlchemy.

### 2. Watch Discord bots (starting from a spike)
Detect when a Discord bot goes offline using a watcher bot (`discord.py`), requiring only outbound connections from the administrator's machine.
* **Why it matters:** this was the clearest unmet need from the original user interview.
* **Honest status:** starts from a time-boxed 2-hour spike (planned Dec 3–9) to measure detection speed and check how frozen-but-connected bots behave. If the spike fails the reliability bar, this falls back to local heartbeat monitoring.
* **Good for:** someone familiar with Discord bots and gateway intents.

### 3. Watch Slack bots (starting from a spike)
Follow the same spike-first approach to detect offline Slack bots once Discord bot monitoring settles on a pattern.
* **Good for:** someone who has worked with the Slack API.

### 4. See status at a glance
Add a `service-chaperone status` CLI command first, then a read-only desktop or terminal status view.
* **Why it matters:** today, checking current state means reading terminal output or `journalctl`.
* **Depends on:** item 1 (SQLite store) so a separate process can read state while the daemon runs.
* **Open question:** desktop window (Flet) vs. terminal UI (Textual)—propose an approach in the issue first.
* **Good for:** someone with CLI or UI experience.

### 5. Uptime percentages and outage history
Show uptime percentages and recent outage windows per monitor.
* **Depends on:** item 1 (SQLite check history).
* **Good for:** someone comfortable with SQL queries and reporting.

## Later (wanted, not scheduled)

- **Edit monitors inside the app** instead of editing `config.toml` by hand.
- **SSL certificate expiry warnings** before a certificate lapses.
- **Keyword checks:** flag a page as down if it loads `200 OK` but is missing expected text.
- **Maintenance windows** that pause alerts during planned downtime.
- **Retry/fallback logging for failed Apprise alert deliveries** (persisted once SQLite exists).

## Potential long-term wants (dream)

- **Heartbeat monitors** for services that can call in to Service Chaperone on a local network.
- **Native Linux packaging:** `.deb`, AUR package, or AppImage alongside `pipx`.

## Not planned

Deliberate non-goals (same as [docs/design.md](design.md)). If you think one is wrong, open an issue and make the case:

- **Hosted or cloud deployment:** Service Chaperone is a local, $0-to-run tool by design.
- **Windows and macOS support:** background operation relies on Linux `systemd` and `libnotify`.
- **Enterprise on-call features:** escalation chains, paging rotations, or multi-user team accounts.