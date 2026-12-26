# Changelog

This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-12-26

First release. Alpha: tested on the fake server only, never on the real gateway.

### Added

- Guides for Django, FastAPI and Flask, and the fake server; `CONTRIBUTING.md`.
- Ready-made routes for FastAPI (`satim.fastapi`, extra `fastapi`) and Flask (`satim.flask`, extra `flask`): return page, receipt and PDF.
- Demo shop in `demo/`: a small Django cinema in Arabic, French and English, running on the fake server, with a Docker image.
- Django app (`satim.django`, extra `django`): payment and refund models, signals sent once, result page, checkout tag, admin with refunds, and the `satim_reconcile` command. For Django 5.2 to 6.1.
- Payment receipt (`satim.receipts`, extra `pdf`) in Arabic, French and English, with a PDF.
- `Payment.paid_at`: when the customer paid, if SATIM gives it.
- Core client, sync (`SatimClient`) and async (`AsyncSatimClient`): register, confirm, status and refund, with amounts in dinars and typed answers and errors.
- Fake SATIM server, from the command line (`python -m satim.fake`) or inside tests (`satim.fake.FakeSatim`): accepted, refused, abandoned and never confirmed payments.
- `examples/quickstart.py`: a payment from start to end without a SATIM account.
- Project setup: packaging, tests, linting and continuous integration.

[Unreleased]: https://github.com/aachraf94/satim-python/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/aachraf94/satim-python/releases/tag/v0.1.0
