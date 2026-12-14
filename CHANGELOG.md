# Changelog

All notable changes to free-tier-ledger are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.2] - 2026-12-14

### Fixed

- Invalid dates no longer crash with a traceback: a bad `--now` value or a
  malformed date in an edited ledger JSON (entry `ts`, session
  `started_at`, `credits_expire_at`, `last_active_at`) now exits with a
  one-line `error:` message naming the bad field and value.
- README status lines no longer pin a stale version number.

### Changed

- Daytona preset notes and the README preset table now spell out the
  marketed $200 free compute: the wallet granted $100 on email
  verification and offered another $100 after linking a card (verified
  Dec 2026), so the preset keeps tracking the $100 no-card amount.
  Presets re-checked against provider documentation on 2026-12-14; no
  quota or reset-rule changes.

## [0.1.1] - 2026-12-14

### Added

- Published to PyPI: `pip install free-tier-ledger` now works. Releases
  are uploaded from GitHub Actions via PyPI trusted publishing (no API
  tokens stored in the repository).
- Package metadata: Python 3.10–3.12 classifiers and a Changelog link.

## [0.1.0] - 2026-12-14

### Added

- `ftl` CLI with `init`, `platforms`, `log`, `status`, `warn`, and `export`
  subcommands.
- Platform presets for Kaggle, Google Colab (free), GitHub Codespaces
  (Free), Daytona, InstaBox (Free), and Simular Box (Free), with quota
  sizes and reset rules verified against provider documentation in
  December 2026.
- JSON ledger with per-period usage accounting: entries before the most
  recent reset no longer count against the current quota.
- Timezone-aware reset computation for weekly (e.g. Kaggle, Saturday
  08:00 Asia/Shanghai) and monthly calendars.
- Session start/stop timing; stopping a session logs its duration.
- Warnings for imminent resets, credit expiry, long-running open sessions,
  sleep-deletion risk, and near-empty quotas.
- Markdown status export for READMEs and dashboards.
- Unit test suite (stdlib `unittest`) and GitHub Actions CI for
  Python 3.10–3.12.

[0.1.2]: https://github.com/cecue01/free-tier-ledger/releases/tag/v0.1.2
[0.1.1]: https://github.com/cecue01/free-tier-ledger/releases/tag/v0.1.1
[0.1.0]: https://github.com/cecue01/free-tier-ledger/releases/tag/v0.1.0
