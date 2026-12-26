# Contributing

Bug reports, questions and pull requests are welcome, in English or in French.

**Do you have a SATIM account?** You can help the most. Nobody has run this package against the real gateway yet: tell us what is different from [docs/satim-api.md](docs/satim-api.md). Remove credentials, card numbers and customer names first.

## Set up

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format .
uv run mypy
```

To work on the demo shop: `uv run --group demo python demo/manage.py demo`.

## Rules

- **Public sources only.** Do not share SATIM's private documents, and do not copy code from other packages.
- **No real data:** no credentials, no card numbers, not even in a test.
- **One change per pull request**, with a test, and a line in `CHANGELOG.md`.
- `README.md` and `README.fr.md` say the same thing: change both.
- Pages that the customer sees exist in Arabic, French and English.

The locks that stop double payments only work on a real database server. To test them: PostgreSQL on `localhost`, a database `satim`, user and password `postgres`, then `DATABASE=postgres uv run pytest`.
