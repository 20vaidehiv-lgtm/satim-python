# satim-python

Accept **CIB** and **Edahabia** card payments in any Python app through SATIM, the Algerian payment gateway.

[Version française](README.fr.md)

> **Work in progress.** Nothing is usable yet. The roadmap below shows what is done.

## What it will do

- **Core client:** create, confirm, check and refund a payment, sync or async, in any Python project.
- **Unfinished payments:** SATIM does not call your app back, so the package will re-check payments when the customer closes the page.
- **Fake SATIM server:** test accepted, refused and abandoned payments without a merchant account.
- **Django, FastAPI and Flask:** ready-made parts on top of the core.

The money goes from SATIM to the merchant. This package never holds money and never sees card numbers: the customer enters them on SATIM's page.

## Roadmap

- [x] Project setup
- [ ] Core client
- [ ] Fake SATIM server
- [ ] Django: payment model, admin, return pages, receipt, re-check command
- [ ] Demo shop
- [ ] FastAPI and Flask
- [ ] First release on PyPI

## Development

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

What we know about the SATIM API, and what is still uncertain, is in [docs/satim-api.md](docs/satim-api.md).

## Disclaimer

This is an independent project. It is not affiliated with, endorsed by or certified by SATIM or GIE Monétique. Each merchant still has to pass the official tests before going live.

## License

[MIT](LICENSE)
