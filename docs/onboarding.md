# New Contributor Onboarding

Welcome! This page answers the five questions a new contributor usually has before touching a repository.

## 1. What is Service Chaperone?

Service Chaperone is a free, open-source Linux program (GPL-3.0) for hobbyist and volunteer administrators who run custom services—websites, HTTP proxies, and TCP ports—and want to know within minutes when one goes down without paying for hosted monitoring.

It runs locally on the administrator's machine (in a terminal or as a systemd user service), checks each service on its own interval/timeout/retry schedule, suppresses false alerts when the machine's own internet drops, and notifies via desktop popups (`notify-send`) and/or email and chat webhooks (via Apprise).

To see how the modules fit together before reading code, start with [docs/architecture.md](architecture.md).

## 2. Am I welcome?

Yes. Service Chaperone is maintained by one developer and welcomes first-time open-source contributors, students, and experienced Linux/Python developers alike. Small contributions—a test, a documentation fix, a bug report, or a single focused PR—are genuinely helpful.

Everyone participating in issues, pull requests, and reviews follows the [Code of Conduct](../CODE_OF_CONDUCT.md) (Contributor Covenant 3.0). Conduct concerns can be reported privately to `hackingerror404@gmail.com` with subject line `"Service Chaperone Conduct"` (acknowledged within 3 days).

## 3. How do I start?

Get a local development install running and confirm the automated tests pass before making any edits (full prerequisites and troubleshooting live in [docs/setup.md](setup.md)):

```bash
git clone [https://github.com/hackingerror404/ServiceChaperone.git](https://github.com/hackingerror404/ServiceChaperone.git)
cd ServiceChaperone
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
service-chaperone --version
pytest
```

You should see `service-chaperone 0.1.0` and all tests in `tests/test_core.py` pass in under a second (no internet required).

Before opening a pull request, read CONTRIBUTING.md and docs/git-standards.md. The short version:

- Comment on an issue to claim it before writing code.
- Branch from `main` using `type/issue#-short-desc` (for example, `feat/027-check-config-command`).
- Keep each PR to one logical change, link `Closes #N`, run `pytest` (plus any relevant `dev/try_*.py` script), and update docs if user-facing behavior changed.

## 4. Where do I start?

Start with a small, well-scoped issue so your first PR merges cleanly:

- **Browse starter issues**: Filter open issues by good first issue.
- **Bigger features**: See docs/roadmap.md (SQLite state persistence, Discord/Slack bot monitoring starting from a spike, status CLI/window, and hardening tasks) and docs/known-issues.md for documented tech debt ready to clean up.
- **No issue for your idea yet?** Open an issue first describing the problem and your proposed approach so we can agree on scope before you spend time coding.

## 5. Will anybody respond?

Yes, with realistic solo-maintainer timelines:
- **Issues and pull requests**: I aim to reply and review within 7 days. If life or school delays a review, I will leave a quick note in the thread with a new date rather than leaving you hanging.
- **Code of Conduct reports**: Checked at least once every 2 days, acknowledged within 3 days, with a target decision within 14 days ([suspicious link removed]).
- **Honest expectation**: This is an active solo-maintained project, not a 24/7 staffed team—PRs won't always be reviewed same-day, and if a claimed issue sits idle for a few weeks, check in on the thread before picking it up.