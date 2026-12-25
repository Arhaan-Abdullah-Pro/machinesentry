# Contributing

Thanks for helping MachineSentry watch machines better.

- Open an issue before large changes so we can agree on the workflow first.
- Keep the core dependency-light (numpy + pandas). New heavy dependencies
  belong behind optional extras.
- Every scoring change needs a test with synthetic data showing the effect.
- Run `pytest -q` and `ruff check src tests examples` before opening a PR.
- Never commit real plant data, credentials, or employer/ISRO material.
