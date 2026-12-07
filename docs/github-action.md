# CronPulse Schedule Guard — GitHub Actions guide

`CronPulse Schedule Guard` is a composite GitHub Action that runs CronPulse in
CI. It fails a job when a crontab or systemd timer inventory drifts from the
manifest you committed, so a deleted backup line or a hand-edited timer is
caught in review instead of at 03:00.

- Marketplace: <https://github.com/marketplace/actions/cronpulse-schedule-guard>
- Source: <https://github.com/stackpulse-lab/cronpulse>
- Zero third-party dependencies; the action runs the checked-out tag directly
  through `PYTHONPATH`, so no `pip install` step is needed.

## Complete workflow

The action only reads files in the runner workspace. **Check out the repository
first**, otherwise `path` and `expect` do not exist and the step exits `2`.

```yaml
name: CronPulse schedule guard

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  crontab:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: stackpulse-lab/cronpulse@v0.6.2
        with:
          mode: drift
          path: deploy/crontab
          expect: deploy/cron-manifest.json

  systemd-timers:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: stackpulse-lab/cronpulse@v0.6.2
        with:
          mode: timer-drift
          path: deploy/systemd
          expect: deploy/timers.json
```

You can also keep both checks in one job; each action step is independent and
the first failure stops the job by default.

## Inputs

| Input | Default | Used by | Meaning |
| --- | --- | --- | --- |
| `mode` | `drift` | all | `drift` (crontab), `timer-drift` (systemd), or `check` (one expression). |
| `path` | `""` | `drift`, `timer-drift` | Crontab file, or a `*.timer` file/directory (directories are scanned one level). |
| `expect` | `""` | `drift`, `timer-drift` | JSON manifest committed to the repository. |
| `expression` | `""` | `check` | Five-field cron expression. |
| `tz` | `""` | `check` | IANA timezone, for example `America/New_York`. |
| `system` | `false` | `drift` | Set `true` for system crontabs with a user column (`/etc/crontab`, `/etc/cron.d/*`). |
| `allow-relative` | `false` | `timer-drift` | Set `true` to skip timers using `OnBootSec=` / `OnUnitActiveSec=` instead of a calendar. |
| `json` | `false` | all | Emit JSON instead of text in the job log. |
| `fail-on-drift` | `true` | `drift`, `timer-drift` | Set `false` to report exit `4` drift without failing this step. |

`fail-on-drift: false` only downgrades exit code `4` (drift). It does **not**
hide exit `2` (unreadable/invalid input) or exit `3` (an expression that never
fires); those remain failures on purpose.

## Mode examples

### Crontab drift

```yaml
- uses: actions/checkout@v4
- uses: stackpulse-lab/cronpulse@v0.6.2
  with:
    mode: drift
    path: deploy/crontab
    expect: deploy/cron-manifest.json
```

The manifest is either a JSON list or `{"entries": [...]}`:

```json
[
  {"schedule": "0 3 * * *", "command": "/usr/local/bin/backup.sh"},
  {"schedule": "*/15 * * * *", "command": "/usr/local/bin/collect-metrics.sh"}
]
```

Environment lines (`SHELL=`, `CRON_TZ=`), comments and blank lines in the
crontab are ignored. `@daily` and `0 0 * * *` compare as the same schedule.

### systemd timer drift

```yaml
- uses: actions/checkout@v4
- uses: stackpulse-lab/cronpulse@v0.6.2
  with:
    mode: timer-drift
    path: deploy/systemd
    expect: deploy/timers.json
```

The manifest is a JSON list or `{"timers": [...]}`:

```json
{
  "timers": [
    {"name": "backup.timer", "calendar": "daily", "service": "backup.service"},
    {"name": "report.timer", "calendars": ["Mon..Fri 09:00", "Fri 18:00"]}
  ]
}
```

`Unit=` is part of a timer's identity: changing the service is reported as
`changed`, not as `missing` plus `unexpected`. Drop-ins under `*.timer.d/` are
not merged; point `path` at the specific unit file when a drop-in overrides a
calendar.

### Single expression check

```yaml
- uses: stackpulse-lab/cronpulse@v0.6.2
  with:
    mode: check
    expression: "30 2 * * *"
    tz: America/New_York
```

This mode does not need a checkout. It exits `3` when the expression cannot
fire within eight years (for example `0 0 30 2 *`).

## Exit codes

| Code | Meaning | Typical CI behaviour |
| --- | --- | --- |
| `0` | Manifest matches, or the expression fires. | Pass |
| `2` | Usage error, unreadable file, invalid cron/OnCalendar expression, or Quartz `L`/`W`/`#`. | Fail |
| `3` | Expression never fires within the eight-year window. | Fail |
| `4` | Drift, duplicate entries, or never-firing entries in a manifest check. | Fail unless `fail-on-drift: false` |

## Troubleshooting

**The step exits `2` with “cannot read”.** Add `actions/checkout@v4` before the
action, and make sure `path` / `expect` are relative to the repository root, not
to the workflow file.

**The workflow passes but drift exists.** Check `fail-on-drift` first; `false`
intentionally converts exit `4` into a green step. Use `json: true` and inspect
`missing`, `unexpected`, `changed`, `duplicates` and `never_fires`.

**A system crontab reports every line as unexpected.** Set `system: true` so the
user column is parsed; otherwise that column is treated as part of the command.

**`timer-drift` exits `2` on a host with relative timers.** Timers triggered by
`OnBootSec=` or `OnUnitActiveSec=` have no fixed calendar. Either set
`allow-relative: true` to skip them explicitly, or remove those units from the
inventory you reconcile.

**The Action cannot be found on Marketplace.** Reference it by repository and
tag (`stackpulse-lab/cronpulse@v0.6.2`) exactly as shown above; the Marketplace
listing is a discovery page, not a different ref.

## Reproduce locally

The repository ships runnable examples under `examples/`:

```console
python3 -m cronpulse drift examples/crontab --expect examples/cron-manifest.json
python3 -m cronpulse timer-drift examples/systemd --expect examples/timers.json
```

Both commands exit `0` on the committed examples. Edit one schedule and rerun to
see exit `4` without touching a workflow.
