# Service Chaperone — Architecture Overview (As-Built, v0.1)

This document describes how Service Chaperone actually works at `v0.1`. For the original design (including deferred features like SQLite storage, a status window, and bot monitoring), see [docs/design.md](design.md) and [docs/roadmap.md](roadmap.md).

## System context

Service Chaperone runs as a single local Python process on the administrator's Linux machine—either in a terminal (`service-chaperone run`) or in the background as a systemd user service (`service-chaperone.service`). Every network connection is outbound; nothing listens on a port or requires a hosted server.

```
flowchart LR
    Admin[Administrator] -->|edits| Config[(config.toml)]
    Admin -->|starts / inspects logs| CLI[service-chaperone]
    Systemd[systemd user service] -->|manages & logs to journald| CLI

    subgraph Local Linux Machine
        CLI
    end

    CLI -->|HTTP GET / proxy / TCP connect| Targets[Monitored Services\nWebsites · HTTP Proxies · TCP Ports]
    CLI -->|TCP :443 self-check| RefHosts[Reference Hosts\n1.1.1.1:443 · 8.8.8.8:443]
    CLI -->|notify-send| Desktop[Linux Desktop Notifications]
    CLI -->|Apprise URLs| Remote[Email / Discord / Webhook Alerts]
```

## Components and repository map

All runtime code lives under `src/service_chaperone/` in small, focused modules:

| Module | Responsibility | Talks to |
| --- | --- | --- |
| `cli.py` | Parses CLI flags (`--version`, `run`, `--config`), configures logging (silencing `apprise` logs to protect secrets), wires components together, and handles clean shutdown (`SIGINT` / `SIGTERM`). | `config.py`, `connectivity.py`, `notify.py`, `engine.py`, `scheduler.py` |
| `models.py` | Frozen dataclasses (`Monitor`, `Config`, `CheckResult`) and ServiceState (`UP`, `DOWN`, `UNKNOWN`). Secrets (`Monitor.proxy`, `Config.notify`) use `repr=False`. | Imported across the package. |
| `config.py`  | Loads and validates TOML via stdlib `tomllib`, enforces per-type rules (`website`, `proxy`, `port`), validates Apprise `notify` URLs at startup, and redacts credentials from errors. | `models.py`, `apprise` |
| `scheduler.py` | Registers one APScheduler interval job per monitor (running immediately on startup, then every `interval` seconds), dispatches to the matching check runner, and hands results to the engine. | `apscheduler`, `checks/*`, `engine.py` |
| `checks/website.py` | Performs an HTTP/HTTPS `GET` with `httpx` (`trust_env=False` so shell proxy env vars are ignored) and returns `CheckResult` with response time or error text. | `httpx`, `models.py` |
| `checks/proxy.py` | Sends a request through an `http://` or `https://` proxy to the configured test URL (default `https://example.com`) using `httpx`. | `httpx`, `models.py` |
| `checks/port.py` | Opens a TCP connection via `socket.create_connection` to `host:port` within `timeout` seconds. | stdlib `socket` | `models.py` |
| `connectivity.py` | Probes `1.1.1.1:443` and `8.8.8.8:443` over TCP in parallel (`is_online()`), caches `"offline"` results for 10s (never caches `"online"`), and detects loopback targets (`is_loopback_monitor()`). | stdlib `socket`, `models.py` |
| `engine.py` | Thread-safe in-memory state machine (`Engine`, `MonitorStatus`). Tracks consecutive failures per monitor, runs the connectivity self-check before declaring a remote monitor `DOWN`, pauses alerts while offline, and emits state transitions only on real changes. | `connectivity.py`, `models.py`, `notify.py` (via callback) |
| `notify.py` | `Notifier` delivers `DOWN` and recovery alerts via `notify-send` (`libnotify`) and any configured Apprise URLs, without logging URL credentials or tokens. Offline notices go to desktop only. | `notify-send`, `apprise`, `models.py` |

```
flowchart TD
    TOML[(config.toml)] --> Config[config.py\nload_config]
    Config -->|Config: monitors + notify URLs| CLI[cli.py\nrun_command]

    CLI --> Sched[scheduler.py\nAPScheduler BlockingScheduler]
    CLI --> Eng[engine.py\nEngine + in-memory MonitorStatus]
    CLI --> Notif[notify.py\nNotifier]

    Sched --> Web[checks/website.py]
    Sched --> Proxy[checks/proxy.py]
    Sched --> Port[checks/port.py]

    Web & Proxy & Port -->|CheckResult| Eng
    Eng -->|on would-be DOWN or while offline| Conn[connectivity.py\nTCP 443 parallel probe]
    Eng -->|state change: DOWN / UP| Notif
    Eng -->|offline transition| Notif

    Notif --> Desk[notify-send]
    Notif --> App[Apprise URLs]
```

## Core runtime flows

**Normal outage and recovery**
1. `cli.py` calls `load_config()` and exits with status `1` if anything in `config.toml` (monitors or `notify` URLs) is invalid.
2. `scheduler.py` schedules one APScheduler job per monitor and triggers an immediate initial check.
3. Each check runner returns a `CheckResult(ok, response_ms, error)` to `Engine.handle_result()`.
4. `MonitorStatus` starts in `UNKNOWN`:
- A passing check sets `UP` silently (quiet at startup) and resets consecutive failures to `0`.
- A failing check increments consecutive failures. Once failures reach `retries + 1` on a non-`DOWN` monitor, the engine probes connectivity (unless the target is loopback).
5. If online, the engine marks the monitor `DOWN` and calls `Notifier.notify()`, which sends a desktop popup and forwards to every configured Apprise URL. Further failures while `DOWN` do not repeat the alert.
6. When a later check succeeds, the engine marks the monitor `UP` and triggers one recovery alert.

Worst-case detection time is `(retries + 1) × interval + timeout`.

**Local internet drop (self-check)**
1. When a remote monitor's failure would cross `retries + 1`, Engine probes `1.1.1.1:443` and `8.8.8.8:443` in parallel outside its lock.
2. If either host connects, the machine counts as online. If both fail, `Connectivity` caches the offline result for 10 seconds, `Engine` holds failure counts without marking any service `DOWN`, and fires one `"Service Chaperone is offline"` desktop alert naming both reference hosts.
3. While offline, subsequent results refresh `is_online()` (cheap due to the 10-second cache). As soon as connectivity returns, `Engine` clears the offline flag, resets non-loopback failure counts to `0`, and logs restoration.
4. Loopback targets (`127.0.0.1`, `::1`, `localhost`) skip the self-check so local services still alert when the internet is down.

## Intentionally absent in v0.1

These components appeared in `docs/design.md` and were deliberately deferred to docs/roadmap.md:
- No SQLite database (`Store`): Monitor state lives in memory inside `Engine._statuses` and resets when the process restarts.
- No status command or GUI window: Current status is viewed in terminal output or `journalctl --user -u service-chaperone`.
- No Discord or Slack watcher bot: Only `website`, `proxy`, and `port` check runners exist.