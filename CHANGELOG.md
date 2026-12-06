# Changelog

All notable changes to CronPulse are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
the project adheres to [Semantic Versioning](https://semver.org/).

## [0.6.2] - 2026-12-06

### Added
- Composite GitHub Action (`action.yml`, **CronPulse Schedule Guard**) with zero third-party dependencies and Marketplace branding (`clock` / `blue`), supporting `drift`, `timer-drift`, and `check` modes.
- Regression tests in `tests/test_action.py` validating action metadata and CLI invocation paths.

## [0.6.1] - 2026-11-26

### Changed

- Publish to PyPI as `cronpulse-cli` through OIDC trusted publishing
  (`.github/workflows/publish.yml`). The import name and the command stay
  `cronpulse`; there is no behaviour change.

## [0.6.0] - 2026-11-25

### Added

- `cronpulse timer-drift PATH... --expect timers.json`: reconcile systemd
  `*.timer` calendars against a manifest. Reports `missing` / `unexpected` /
  `changed` units, duplicate `OnCalendar=` lines and never-firing entries,
  with `--json` output and exit code `4`. `Unit=` is part of a timer's identity;
  relative triggers (`OnBootSec`, `OnUnitActiveSec`, …) fail with exit `2`
  unless `--allow-relative` is given.

## [0.5.1] - 2026-11-25

### Fixed

- Re-published the 0.5.0 feature set as 0.5.1 with the wheel and sdist attached,
  after the 0.5.0 release page was created without assets.

## [0.5.0] - 2026-11-25

### Added

- `cronpulse calendar <spec>` previews systemd `OnCalendar=` expressions:
  shortcuts (`minutely` … `yearly`), weekday prefixes (`Mon..Fri`,
  `Sat,Sun`), date `[YYYY-]MM-DD`, time `HH:MM[:SS]`, `*` / `N` / `N..M` /
  `N/M` components and month names, plus `--after`, `--tz`, `--json` and a
  normalised form in the output.
- Unsupported syntax (`~`, `?`, fractional seconds, trailing timezone
  suffixes) is rejected with exit `2` instead of being approximated;
  never-firing specs exit `3`.

## [0.4.0] - 2026-11-25

### Added

- `cronpulse drift <crontab> --expect <manifest.json>`: compare a user
  crontab, `/etc/crontab` or `/etc/cron.d/*` file with a checked-in manifest.
  Semantic comparison treats `@daily` as `0 0 * * *`, expands `1-5` to a list
  and ignores comments, blank lines and `NAME=value` environment lines.
  Prints `missing` / `unexpected` / `changed`, warns about duplicate and
  never-firing entries, and exits `4` on drift (`2` on invalid input).

## [0.3.0] - 2026-11-24

### Added

- `UnsupportedQuartzError` for Quartz-only syntax (`L`, `LW`, `L-n`, `nW`,
  `nL`, `n#k`). The message names the field, explains the meaning and suggests
  the Vixie cron equivalent, so users can tell a typo from a dialect mismatch.
  The error is still a `CronError`, so CLI text and exit code `2` are unchanged.

## [0.2.0] - 2026-11-24

### Added

- DST-aware preview: `CronExpr.scan()` returns `runs`, `skipped` and
  `ambiguous` when a timezone is supplied. Wall-clock times skipped by a spring
  forward transition are reported instead of silently dropped; repeated autumn
  times return both real instants sorted by UTC.
- `next` / `check` print `note: skipped/occurs twice …`, `--json` gains
  `dst.skipped` / `dst.ambiguous`, and `explain` mentions the system timezone,
  Vixie cron's `CRON_TZ` and the fact that systemd timers ignore `CRON_TZ`.

## [0.1.0] - 2026-11-24

### Added

- First release: 5-field cron parser (lists, ascending ranges, steps, month and
  weekday names, Sunday as `0` or `7`, `?` and `@` macros), `next` preview with
  IANA timezones, `check` never-fires detection over an 8-year window (exit `3`)
  and `explain` field expansion with a day-of-month/day-of-week OR note.
- 47 unit tests, GitHub Actions CI on Python 3.9–3.13, wheel + sdist assets.
