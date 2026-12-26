# Changelog

This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Core client, sync (`SatimClient`) and async (`AsyncSatimClient`): register, confirm, status and refund, with amounts in dinars and typed answers and errors.
- Fake SATIM server, from the command line (`python -m satim.fake`) or inside tests (`satim.fake.FakeSatim`): accepted, refused, abandoned and never confirmed payments.
- `examples/quickstart.py`: a payment from start to end without a SATIM account.
- Project setup: packaging, tests, linting and continuous integration.
