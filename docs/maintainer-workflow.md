# Maintainer workflow

How free-tier-ledger is maintained, including where AI-assisted review
(Codex-style coding agents) is used and where a human decides. This
document describes the actual workflow for this single-maintainer project;
it is written so contributors know what to expect.

## Roles

- **Maintainer (human, @cecue01):** owns the roadmap, reviews every pull
  request, approves every merge, cuts releases, and is the only person who
  can push to `main` or publish. All merge decisions are human decisions.
- **Contributors:** open issues and pull requests. Preset corrections with
  links to current provider documentation are the most valuable input,
  because free-tier rules change frequently.
- **AI coding agents (e.g. Codex):** used as review and drafting
  assistants under the maintainer's direction, as described below. Agents
  do not merge, do not publish releases, and do not speak for the project.

## Pull request review

Every PR — including the maintainer's own — goes through the same checks:

1. **CI must be green.** GitHub Actions runs the full `unittest` suite on
   Python 3.10, 3.11, and 3.12, plus a CLI smoke test and a package build
   (see `.github/workflows/ci.yml`). No merge with failing CI.
2. **Agent-assisted first pass.** The maintainer asks a coding agent to
   review the diff for the failure modes that matter in this codebase:
   - reset-calendar math (weekly/monthly boundaries, timezone handling,
     DST-adjacent edges) and whether tests pin the exact dates;
   - warning thresholds (does a new warning fire too early, too late, or
     never?);
   - ledger backward compatibility (existing user JSON must keep loading);
   - for new platform presets: whether the claimed quota/reset rules match
     the provider documentation linked in the PR, and whether the preset
     notes state estimates as estimates.
   Agent findings are treated as review comments to verify, not as
   verdicts. The maintainer re-checks each finding against the code and
   the linked provider docs before requesting changes or approving.
3. **Human review and approval.** The maintainer reads the final diff,
   runs the tests locally for behavior changes, and approves or requests
   changes. Only the maintainer merges.

## Issue triage

- New issues get a first response from the maintainer: confirm the bug,
  ask for the missing detail (version, command, provider-doc link for
  preset claims), or close with a reason.
- Agents may be used to draft reproduction steps or to check whether a
  reported reset date matches the calendar math, but the maintainer
  verifies the reproduction before labeling an issue `bug`.
- Preset-correction issues are verified against the provider's current
  documentation before any preset value changes; the verification date is
  recorded in the commit/PR so future readers can judge freshness.
- Security reports are handled privately per [SECURITY.md](../SECURITY.md),
  never in public issues.

## Releases

1. The maintainer updates `CHANGELOG.md` and bumps the version in
   `pyproject.toml` and `src/free_tier_ledger/__init__.py`.
2. A release-notes draft may be generated with agent assistance from the
   changelog and merged PR titles; the maintainer edits it for accuracy —
   in particular, release notes never claim users, downloads, or adoption
   the project does not have.
3. The maintainer tags `vX.Y.Z`. The release workflow
   (`.github/workflows/release.yml`) re-runs the test suite, builds the
   sdist and wheel, and attaches them to the GitHub release.
4. The maintainer verifies the built artifacts install and run
   (`pip install` from the wheel, then `ftl --version` and a smoke run)
   before announcing anything.

## What agents are not used for

- Merging, approving, or closing contributions without human review.
- Writing public statements (release announcements, issue replies) that
  go out unedited under the maintainer's name.
- Inventing preset facts: every quota or reset value must trace back to
  provider documentation a human has checked, with a date.
- Handling credentials: this project needs none, and reports containing
  tokens are asked to rotate them and re-file without the secret.
