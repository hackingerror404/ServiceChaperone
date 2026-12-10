# Known Issues and Technical Debt

Every labeled throwaway corner, deliberate MVP cut, and unfixed audit or onboarding finding lives here. Documented debt is meant to prevent surprises for users and give contributors clear places to help.

## Throwaway corners and deliberate `v0.1` cuts

| Issue | What it means for you | Planned fix | Lives in |
|---|---|---|---|
| **State is kept in memory only** | After a restart (reboot, crash, or `systemctl --user restart`), Service Chaperone forgets what was already down and will alert again once `retries + 1` checks fail. | Roadmap #1: persist state and history in SQLite | `engine.py`, `docs/systemd.md`, issue #30 |
| **No status command or status window** | Checking what is currently up or down requires reading terminal output or `journalctl --user -u service-chaperone`. | Roadmap #4: `service-chaperone status` CLI, then read-only window | `cli.py`, `docs/roadmap.md`, issue #31 |
| **Discord and Slack bots aren't monitored** | Only `website`, `proxy`, and `port` checks are supported in `v0.1`. | Roadmap #2–#3, starting with a time-boxed spike | `checks/`, `docs/roadmap.md`, issues #13, #14 |
| **Self-check reference hosts are hardcoded** | Connectivity checks always probe `1.1.1.1:443` and `8.8.8.8:443`. On a restricted network that blocks TCP/443 to both IPs, remote outages are held as "offline". | Good first issue: make reference hosts configurable in `config.toml` | `connectivity.py`, issue #60 |
| **SOCKS proxies aren't supported** | `socks5://` and other SOCKS schemes are rejected at startup. Only `http://` and `https://` proxies work. | Good first issue: add `httpx[socks]` support | `config.py`, `checks/proxy.py`, issue #61 |
| **No retry queue for failed Apprise alert deliveries** | If an SMTP server or webhook fails during an alert, `Notifier` logs a warning and continues without retrying later (desktop notification is still attempted). | Wanted: retry with backoff and record delivery status once SQLite exists | `notify.py`, issue #62. |

## Testing, documentation, and onboarding debt

| Issue | What it means for you | Planned fix | Lives in |
|---|---|---|---|
| **Partial automated test coverage** | Core engine, connectivity, config validation, and notifier logic are covered by `pytest` (`tests/test_core.py`), while live/socket integration scenarios still live in manual `dev/try_*.py` scripts. | Migrate remaining `dev/try_*.py` checks into `tests/` and CI | `tests/`, `dev/`, `docs/git-standards.md`, issue #63. |

## Intentional behavior (by design)

| Behavior | Why | Lives in |
|---|---|---|
| **Environment proxy variables are ignored** | Website checks pass `trust_env=False` so `HTTP_PROXY`/`HTTPS_PROXY` shell variables never silently hijack monitors; each monitor checks exactly what is in `config.toml`. | `checks/website.py` |
| **Desktop popups require `notify-send` and a graphical session** | Without `libnotify` or an active desktop session (e.g., headless servers), desktop popups log a warning and do not crash. Configure `notify = [...]` in `config.toml` for email/webhook alerts instead. | `notify.py`, `docs/setup.md`, `docs/config.md` |