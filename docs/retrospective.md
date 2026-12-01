# Service Chaperone — Project Retrospective

| | |
|---|---|
| **Author** | Hazel Hacking |
| **Date** | 2026-11-30 |
| **Scope covered** | CP2 through Milestone 2 + Issue #28 (commit `dd14373`) |
| **Links** | [proposal](proposal.md) · [design](design.md) · [MVP plan](mvp-plan.md) · [test results](test-results.md) · [roadmap](roadmap.md) · [known issues](known-issues.md) |

---

## 1. What assumptions held — and which didn't

### The need (user and reach)

* **Target user and problem:** CP2 and CP3 assumed that hobbyist and volunteer Linux administrators running custom services (websites, proxies, and bots) lack a free, local tool to detect outages without checking by hand or hearing from a user first.
  * **Verdict — Partially held (technical fit validated, broader reach untested).** The local, $0-to-run workflow—define monitors in TOML, install via `pipx`, run on Linux—held up cleanly. One external tester installed and ran Service Chaperone before Milestone 1 and succeeded after minor README and setup-doc fixes (such as explicitly listing `notify-send` as a prerequisite in commit `1e7a926`). However, the tool has not yet been put in front of a wider group of volunteer admins or tested by the original interviewee on their live services, so real-world adoption and discovery remain unverified.
* **Service mix:** CP3 emphasized that web-only monitors miss what hobbyist admins actually run—specifically proxies and Discord bots.
  * **Verdict — Held as a problem, partially met by v0.1.** Website, HTTP proxy, and TCP port checks all shipped and work end-to-end. Discord and Slack bot monitoring—the interviewee's most distinctive need—were deferred to the roadmap, leaving a clear gap between the original need statement and what ships today.

### The plan (scope vs. time, and the risks)

* **Scope against time:** CP3 budgeted 40 hours (11 learning, 5 testing, 3 packaging, 4 buffer, 17 feature code) for website, proxy, port, and Discord bot checks, SQLite storage, Apprise alerts, a systemd daemon, and a Flet status window. By `design.md`, §7 flagged that the realistic budget might be closer to 27 hours, and `roadmap.md` revised the actual build window to roughly 15 hours per milestone for a solo developer.
  * **Verdict — Did not hold; cutting scope early saved the release.** The initial 40-hour feature set was roughly double what fit once config validation, error handling, documentation, PR hygiene, and multi-day verification were factored in. Scoping M1 down to a single vertical slice (websites + retries + desktop alerts) and M2 to proxies, ports, self-check, systemd, and verification let every M1 and M2 milestone item land on time—with enough margin left to also complete Issue #28 (email/Apprise alerts, PR #56).
* **First risk named in CP3 (`Bot communication`):** *"Bot communication proves to be a significant difficulty compared to the rest of the app functions"* (mitigation: move bot monitoring to a future addition).
  * **Verdict — Held.** Rather than jeopardizing the core daemon on Discord's gateway and presence intents without a completed spike, bot monitoring stayed deferred to the roadmap with a time-boxed 2-hour spike scheduled for Dec 3–9.
* **Dependency risk in `mvp-plan.md` (`Apprise` for everything):** CP3 assumed one library (Apprise) would cover both Linux desktop notifications and email/chat.
  * **Verdict — Partially failed, recovered cleanly.** During M1, Apprise's desktop plugin proved to be disabled in a normal `pip` install, forcing a pivot to calling `notify-send` directly (`libnotify`). The core dependency stack (`httpx`, `apscheduler`, `notify-send`) integrated cleanly, and Apprise still delivered on its original promise for remote channels when added back for email and webhook URLs in Issue #28 (`dd14373`).

### The build (the three ranked claims from `mvp-plan.md`)

1. **Need — An outage is detected and the administrator is told in time (within `(retries + 1) × interval + timeout`):**
   * **Held.** Verified in the M1 website demo and extended across all three check types in M2 (`dev/try_multi_outage.py` with `interval = 2.0s`, `timeout = 1.0s`, `retries = 1`, budget `5.0s`): website alerted in `3.50s` (recovery `1.50s`), proxy in `3.50s` (recovery `1.45s`), and TCP port in `3.49s` (recovery `1.48s`).
2. **Technical — Several services are tracked independently, including at the same time (no shared state or slow-check blocking):**
   * **Held.** Stopping multiple sites together in M1 produced separate alerts with no repeated notifications while down, avoiding `mvp-plan.md`'s falsifier. In M2, taking a local website, proxy, and TCP port down and up sequentially produced exactly `1` `DOWN` and `1` recovery alert per service and `0` alerts on healthy sibling monitors (`docs/test-results.md`).
3. **Usability — Someone other than the author can get from clone to a first alert, unaided:**
   * **Partially held.** An external tester installed and ran Service Chaperone before Milestone 1 and confirmed it worked once small setup/README gaps were cleaned up. However, no second unaided test was run after M2 and Issue #28 added proxy/port configs, systemd installation (`docs/systemd.md`), and Apprise email setup (`docs/config.md`), so the current onboarding path has not been re-validated by fresh eyes.

*(Beyond the v1 claims, M2 also verified multi-day stability and offline suppression: a 67-hour run against a live website, local HTTP proxy, and TCP port produced `0` false `DOWN` alerts and `0` crashes, and a ~3.5-minute Wi-Fi disconnect triggered `1` offline notification and `0` `DOWN` alerts before resuming normally.)*

### The cuts

| Cut / Deferral | Where it went | Right call? |
|---|---|---|
| **Proxy checks, port checks, self-check, systemd** (deferred from M1) | Built in M2 | **Yes.** Keeping M1 to websites proved the scheduler, config loader, and engine early; M2 then slotted in new check types and the self-check cleanly. |
| **Email / Apprise alerts** (deferred to roadmap as a `good first issue`) | Built right after M2 (PR #56) | **Yes.** Deferring it protected M1/M2 deadlines, and the isolated notifier boundary made it straightforward to add once the core was stable. |
| **SQLite persistence & check history** | Roadmap (#1) | **Yes for schedule, biggest current gap.** In-memory state kept M1/M2 simple, at the documented cost of re-alerting on already-down services after a restart. |
| **Flet read-only status window** | Roadmap (#4) | **Yes.** Decoupling monitoring from the UI meant cutting the window cost zero reliability and followed the proposal's terminal fallback. |
| **Discord & Slack bot monitoring** | Roadmap (#2–#3, spike Dec 3–9) | **Right for risk, painful for user fit.** It kept the project from stalling on unverified gateway behavior, though it leaves the original interviewee's bot need unmet for now. |
| **Automated test suite** (*"Dropped for now"* in `mvp-plan.md`) | Manual `dev/try_*.py` scripts | **Helpful for M1, costly by M2.** Manual scripts got M1 moving fast, but by M2 and PR #56 re-running every script by hand on cross-cutting changes became repetitive and error-prone. |
| **Cloud hosting & Windows/macOS** (original non-goals) | Out of scope | **Yes.** Staying Linux-native and $0-to-run kept `pipx` and systemd packaging straightforward. |

---

## 2. What the MVP validated, and what it didn't

### Validated by evidence

* **Core monitoring engine and check types:** Websites, HTTP proxies, and TCP ports run concurrently on per-monitor `interval`, `timeout`, and `retries` schedules via APScheduler, `httpx`, and sockets, with startup validation and credential redaction (`dev/try_config.py`, `dev/try_proxy.py`, `dev/try_port.py`).
* **Outage detection and recovery accuracy:** Scripted multi-outage testing confirmed exact 1-DOWN / 1-recovery behavior within `(retries + 1) × interval + timeout` and zero cross-talk across all three service types (`docs/test-results.md`).
* **Long-running stability and offline suppression:** A 67-hour live run logged zero false `DOWN` alerts and zero crashes; a live Wi-Fi drop confirmed that the parallel TCP self-check (`1.1.1.1:443` and `8.8.8.8:443`) suppresses false `DOWN` floods and fires a single offline notice (`docs/test-results.md`, `dev/try_connectivity.py`).
* **Background execution via systemd:** Verified as `service-chaperone.service`, restarting automatically after `kill -9`, logging to `journalctl`, and handling boot behavior with and without `loginctl enable-linger` (`docs/systemd.md`).
* **Headless alert delivery:** Apprise integration (`notify = [...]` in `config.toml`) sends `DOWN` and recovery alerts alongside desktop popups, fails fast at startup on invalid URLs, and keeps passwords/tokens out of logs and error output (PR #56, `dev/try_apprise_notify.py`, plus live email test).

### Not validated — open questions stated plainly

* **Post-M2 onboarding clarity and sustained user adoption:** Only one external tester ran Service Chaperone (before M1). I have not yet verified whether a new Linux admin can follow the expanded docs (`docs/setup.md`, `docs/config.md`, `docs/systemd.md`) without getting bogged down, or whether admins keep it running week-to-week.
* **Bot monitoring feasibility:** Until a future spike occurs, I do not know whether a `discord.py` watcher bot detects dead bots quickly and reliably enough, or how often a frozen-but-connected bot creates a silent blind spot.
* **State continuity across restarts:** Monitor state lives in memory, so a reboot or crash causes already-down services to alert again. SQLite persistence under concurrent daemon writes and CLI/UI reads (WAL mode) remains unbuilt and untested.
* **Restricted networks and proxy edge cases:** SOCKS proxies (`socks5://`) are rejected at startup, and the self-check reference hosts (`1.1.1.1:443`, `8.8.8.8:443`) are hardcoded—networks blocking TCP/443 to both IPs will permanently treat remote outages as "offline."
* **Full written soak and live-outage durations:** The recorded soak run ran 67 hours (vs. the 72-hour target), the Wi-Fi disconnect lasted ~3.5 minutes (vs. 5 minutes), and multi-outage verification ran locally over ~40 seconds rather than across a 24-hour live window.

---

## 3. What I'd do differently

### Process

1. **Use `pytest` in CI from Issue #1 instead of manual `dev/try_*.py` scripts.** Running standalone scripts worked when there were two modules, but by PR #56 (changing `load_config()` to return a `Config` dataclass) every cross-cutting edit meant manually remembering to run half a dozen scripts. Wiring `pytest` into GitHub Actions at the start would catch regressions automatically and give contributors a single command to verify PRs.
2. **Schedule outside doc read-throughs at every milestone, not just once before M1.** The pre-M1 external test caught real gaps (like missing `notify-send`), but documentation expanded across `README.md`, `docs/setup.md`, `docs/systemd.md`, and `docs/config.md` without another outside pass. Having external testers review the guide after each milestone would keep instructions shorter, clearer, and less overwhelming.
3. **Size solo milestones around ~15 hours from the start.** Starting from an optimistic 40-hour proposal created unnecessary re-scoping between CP3, `design.md`, and `mvp-plan.md`. Committing to a tight ~15-hour core with a separate stretch queue would have kept early docs aligned with reality.

### Product

1. **Lock down one canonical name across package, CLI, config directory, and systemd unit on day one.** Early issues and docs mixed `chaperone` and `service-chaperone` (and `src/chaperone` vs. `src/service_chaperone`), creating avoidable edits in issue descriptions and unit files.
2. **Return a top-level `Config` container from `load_config()` from the beginning.** Returning a raw `list[Monitor]` in M1 meant adding the first top-level setting (`notify = [...]`) broke every caller (`cli.py`, `dev/try_config.py`, `dev/try_multi_outage.py`). Starting with a `Config` dataclass makes future top-level options non-breaking.
3. **Make self-check reference hosts configurable alongside Issue #23.** Hardcoding `1.1.1.1:443` and `8.8.8.8:443` shipped quickly, but adding an optional `reference_hosts` setting at the same time would have avoided shipping a known failure mode on restricted networks.

---

## 4. Where the project goes next as others join

Service Chaperone now has a working, tested Linux core (website, HTTP proxy, and TCP port checks; connectivity self-check; desktop and email/Apprise alerts; and a systemd user service). Because check runners, scheduling, state transitions, and notification delivery are separated into focused modules, contributors can pick up individual roadmap items without rewriting the core. Consistent with [docs/roadmap.md](roadmap.md), the next concrete steps are:

1. **SQLite state and check history (Planned #1 — highest priority):** Persist monitor state and check results in a single SQLite file so restarts stop repeating `DOWN` alerts, unlocking status views and uptime history.
2. **Discord and Slack bot monitoring, starting with the spike (Planned #2–#3):** Run the time-boxed 2-hour `discord.py` presence spike (Dec 3–9) before writing production code. If the spike fails the reliability bar, record the result honestly and fall back to local heartbeat monitoring rather than shipping an unreliable watcher.
3. **Status at a glance and uptime history (Planned #4–#5):** Build a `service-chaperone status` CLI command reading from SQLite first, then evaluate a read-only window (Flet or a TUI), followed by uptime percentages and outage history.
4. **Contributor-friendly hardening and usability polish:** Migrate the `dev/try_*.py` scripts into a CI-backed `pytest` suite, make connectivity self-check hosts configurable in `config.toml`, add SOCKS proxy support, and tighten `docs/setup.md` and `docs/config.md` with fresh external testers.

Non-goals remain unchanged: Service Chaperone stays a free, local Linux tool - no hosted cloud service, no Windows/macOS port, and no enterprise on-call paging features.