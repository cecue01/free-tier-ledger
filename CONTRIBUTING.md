# Contributing to free-tier-ledger

Thanks for your interest. This is a small, single-maintainer project, so
clear reports and small, focused changes are the most helpful.

## Reporting bugs and preset corrections

- Use the bug report template. Include your Python version, the exact
  command you ran, and the output you got vs. what you expected.
- **Preset corrections** (a quota or reset rule changed) are first-class
  contributions: open an issue with a link to the provider documentation
  showing the current rule, and note the date you checked it. Free-tier
  terms change often; dated sources keep the presets honest.
- Never paste API tokens, account IDs, or other credentials into issues.

## Development setup

No third-party dependencies: the package and tests use only the Python
standard library (3.10+).

```bash
git clone https://github.com/cecue01/free-tier-ledger.git
cd free-tier-ledger
python3 -m unittest discover -s tests -v   # run the test suite
PYTHONPATH=src python3 -m free_tier_ledger --help
```

To try your change end to end, use a scratch ledger:

```bash
PYTHONPATH=src python3 -m free_tier_ledger init --file /tmp/test-ledger.json
PYTHONPATH=src python3 -m free_tier_ledger status --file /tmp/test-ledger.json
```

## Making a change

1. Fork the repo and create a branch from `main`.
2. Keep changes focused: one fix or one feature per pull request.
3. Add or update tests for behavior changes. Reset-calendar and warning
   logic changes need tests that pin the exact dates involved.
4. Run the full test suite and make sure it passes.
5. Describe in the PR what changed, why, and how you tested it. For preset
   changes, link the provider documentation.

## Adding a platform preset

Presets live in `src/free_tier_ledger/presets.py`. A new preset needs:

- the free quota size and what it buys, in plain language;
- the reset calendar (weekly/monthly/none) with timezone, or the
  expiry/deletion rules if it is a one-shot credit;
- session caps and idle-deletion rules if the provider has them;
- a link to the provider documentation in the PR description.

If a platform's quota is not naturally measured in minutes, say so in the
preset notes and open an issue first so we can agree on the unit handling.

## Review and merging

The maintainer reviews every pull request and approves all merges; see
[docs/maintainer-workflow.md](docs/maintainer-workflow.md) for how review
(including AI-assisted review) is used. Expect a first response within a
few days; this is a spare-time project.

## Code of conduct

Participation is governed by [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
