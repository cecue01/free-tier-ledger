# free-tier-ledger

A small ledger and countdown tool for students and indie open-source
maintainers who run experiments on free-tier cloud: Kaggle, Google Colab,
GitHub Codespaces, Daytona, InstaBox, and Simular Box.

Free tiers are generous, but their rules are easy to lose track of: weekly
GPU quotas reset on a fixed weekday, credits expire 90 days after they are
granted, sleeping boxes get deleted, and an idle session left open quietly
burns the quota you meant to spend on actual work. `free-tier-ledger` keeps
one JSON ledger of what you have, what you used, when it resets, and what
needs attention soon — and can export a Markdown status table you can paste
into a README or dashboard.

**Status: early stage, actively maintained.** It is a single-maintainer
project; the core commands below work and are covered by tests, but expect
rough edges and please report them.

## Who maintains this, and why it exists

I am the primary maintainer of free-tier-ledger. I built it because
maintainers without credit cards — students and indie developers outside the
usual billing regions — lose GPU and CI work when free quotas expire
silently or idle sessions burn them, and each platform resets on a different
calendar. The presets here come from real, verified use of all six
platforms, not from marketing pages. There are no downloads to brag about
yet; the project exists to lower the barrier for low-resource maintainers to
keep their own open-source work running. Maintenance (releases, issue
triage, preset updates as providers change their rules) is documented in
[docs/maintainer-workflow.md](docs/maintainer-workflow.md): coding agents
help with first-pass PR review and release-note drafts, and every merge and
release is approved by the maintainer personally.

## Features

- **Platform presets** for Kaggle, Colab, Codespaces, Daytona, InstaBox,
  and Simular Box, with quota sizes and reset rules verified against the
  providers' public documentation in December 2026.
- **Usage logging** in minutes, or by session start/stop so the tool
  measures the duration for you.
- **Timezone-aware reset countdowns** — e.g. Kaggle's Saturday 08:00
  Asia/Shanghai reset is computed in that timezone wherever you run it.
- **Warnings** for quotas resetting soon, credits expiring, sessions left
  open too long, boxes approaching sleep-deletion, and near-empty quotas.
- **Markdown export** of the status table for READMEs and dashboards.
- Standard library only; Python 3.10+. Your data is a plain JSON file you
  can edit, diff, and commit.

## Install

```bash
pip install free-tier-ledger
```

From source:

```bash
git clone https://github.com/cecue01/free-tier-ledger.git
cd free-tier-ledger
pip install .
```

This installs the `ftl` command. Without installing, you can run it as
`PYTHONPATH=src python3 -m free_tier_ledger ...` from the repo root.

## Quickstart

```bash
ftl init                     # create ./free-tier-ledger.json with presets
ftl log kaggle --minutes 95 --note "sd experiment batch"
ftl log codespaces --minutes 240
ftl log simular --start      # start timing a session...
ftl log simular --stop       # ...and log its length when you stop it
ftl status                   # quota / used / remaining / reset countdowns
ftl warn --days 5            # only items needing attention
ftl export                   # Markdown table (add --output FILE to save)
```

Real output from a fresh ledger:

```console
$ ftl init
Created free-tier-ledger.json with 6 platform presets:
  - codespaces: 120 core-hours / month + 15 GB-month storage
  - colab: Dynamic (free T4 when available; no published fixed quota)
  - daytona: $100 no-card credit (approx. 604 h of a 2 vCPU / 4 GiB sandbox at Dec 2026 rates; estimate only)
  - instabox: 1 machine (4 vCPU / 8 GiB), 100 GiB outbound / month
  - kaggle: 30 GPU hours / week (T4 x2; TPU 20 h/week tracked separately)
  - simular: 5000 credits (200 credits/hour for 4 vCPU / 8 GB = 25 h)
Edit credits_expire_at in the JSON where a platform needs one.

$ ftl log kaggle --minutes 95 --note "sd experiment batch"
kaggle: logged 1.6h
$ ftl log codespaces --minutes 240
codespaces: logged 4.0h
$ ftl log simular --start
simular: session started at 2026-12-14T10:30:00Z

$ ftl status
Platform    Quota    Used  Remaining  Next reset            In
----------  -------  ----  ---------  --------------------  -------
codespaces  120.0h   4.0h  116.0h     2027-01-01T00:00:00Z  17d 11h
colab       dynamic  0m    -          -                     -
daytona     604.0h   0m    604.0h     -                     -
instabox    dynamic  0m    -          2027-01-01T00:00:00Z  17d 11h
kaggle      30.0h    1.6h  28.4h      2026-12-19T00:00:00Z  4d 11h
simular     25.0h    0m    25.0h      -                     -
  * simular: session running for 1.7h

Warnings:
  ! simular: session open for 1.7h; if it is idle it is burning quota - stop it when done.

$ ftl warn --days 5
! kaggle: quota resets in 4d 11h (2026-12-19T00:00:00Z); unused quota does not roll over.
! simular: session open for 1.7h; if it is idle it is burning quota - stop it when done.
```

And `ftl export` produces a table like this (see
[examples/README-snippet.md](examples/README-snippet.md)):

| Platform | Quota | Used | Remaining | Next reset | Resets in |
|---|---|---|---|---|---|
| GitHub Codespaces (Free) | 120.0h | 4.0h | 116.0h | 2027-01-01T00:00:00Z | 17d 11h |
| Kaggle | 30.0h | 1.6h | 28.4h | 2026-12-19T00:00:00Z | 4d 11h |
| Simular Box (Free) | 25.0h | 0m | 25.0h | - | - |

## Platform presets

| Platform | Free quota (Dec 2026) | Reset / expiry rule |
|---|---|---|
| Kaggle | 30 GPU hours/week (T4 x2), 20 TPU hours/week | Weekly, Saturday 08:00 Asia/Shanghai (00:00 UTC) |
| Google Colab (free) | T4 when available, no published fixed quota | None; sessions max ~12 h |
| GitHub Codespaces (Free) | 120 core-hours/month + 15 GB-month storage | Monthly |
| Daytona | $100 credit without a card (~604 h of 2 vCPU/4 GiB, estimate); marketed as $200, with the second $100 offered after linking a card | One-shot; expiry shown in console |
| InstaBox (Free) | 1 machine (4 vCPU / 8 GiB), 100 GiB outbound/month | Monthly traffic window; ~30 min idle auto-pause |
| Simular Box (Free) | 5000 credits = 25 h at 200 credits/hour | Credits expire 90 days after grant; box deleted after 14 days asleep |

Free-tier rules change often. The presets are a starting point verified in
December 2026; every value lives in your ledger JSON, so edit it when a
provider changes its terms. Run `ftl platforms` for the full preset notes.

## The ledger file

`ftl init` writes `./free-tier-ledger.json` (override with `--file`). It
contains, per platform: quota size and label, reset rule, session caps,
sleep-deletion days, an optional `credits_expire_at` date you set from your
provider console, plus your usage entries and sessions. A worked example is
in [examples/sample-ledger.json](examples/sample-ledger.json).

Usage counts toward the current reset period only: entries logged before
the most recent reset stay in the file as history but no longer count
against the quota.

## Commands

| Command | What it does |
|---|---|
| `ftl init [--force]` | Create a ledger with the bundled presets |
| `ftl platforms` | List presets with quota/reset rules and notes |
| `ftl log <platform> --minutes N` | Record N minutes of usage |
| `ftl log <platform> --start` / `--stop` | Time a session; stop logs its length |
| `ftl status [--days N]` | Full table plus warnings |
| `ftl warn [--days N] [--idle-minutes M]` | Only expiring/resetting/idle-risk items |
| `ftl export [--output FILE]` | Markdown status table |

All ledger commands accept `--file PATH`. `ftl status`, `warn`, and
`export` also accept `--now ISO8601` to preview a future moment (handy for
testing and demos).

## Roadmap

- Per-platform unit support beyond minutes (core-hours for Codespaces,
  credits for Simular/Daytona, GiB for InstaBox) with explicit conversion.
- Optional read-only quota checks via provider CLIs/APIs where a public,
  token-free or user-token path exists.
- A `ftl plan` helper: given planned jobs and deadlines, suggest which
  platform's remaining quota fits.
- JSON output mode for scripting (`--json` on `status`/`warn`).

Suggestions and corrections to preset facts are welcome as issues — please
link the provider documentation you checked.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports and preset corrections
are especially helpful. The maintainer's review workflow, including how
AI-assisted review is used and where humans approve, is documented in
[docs/maintainer-workflow.md](docs/maintainer-workflow.md).

## License

[MIT](LICENSE) © cecue01

---

## 中文说明

`free-tier-ledger` 是一个给学生和独立开源维护者用的免费云额度账本与倒计时工具，
覆盖 Kaggle、Google Colab、GitHub Codespaces、Daytona、InstaBox、Simular Box
六个平台的免费额度。它解决三个常见问题：额度什么时候重置（例如 Kaggle 每周六
北京时间 08:00 重置 30 小时 GPU 额度）、一次性 credits 什么时候过期（例如
Simular 免费 credits 发放后 90 天过期、盒子连续睡 14 天会被删）、以及忘记停会话
白烧额度。用 `ftl log` 记录用量或用 `--start/--stop` 计时会话，`ftl status`
看剩余量与重置倒计时，`ftl warn` 只看临期与闲置风险，`ftl export` 导出可贴进
README 的 Markdown 状态表。数据只是一个本地 JSON 文件，可编辑、可提交到自己的仓库。

当前为早期阶段、持续维护中，欢迎提 issue 纠正额度事实或报告 bug。
