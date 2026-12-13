"""Allow `python -m free_tier_ledger` as an alternative to the `ftl` script."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
