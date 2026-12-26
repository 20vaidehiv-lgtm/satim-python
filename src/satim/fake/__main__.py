"""`python -m satim.fake`: run the fake SATIM server."""

import argparse

from satim.fake import FakeSatim


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m satim.fake",
        description="Fake SATIM server: try payments without a merchant account.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="default: %(default)s")
    parser.add_argument("--port", type=int, default=8765, help="default: %(default)s")
    parser.add_argument(
        "--timeout",
        type=float,
        default=20 * 60,
        metavar="SECONDS",
        help="before an unpaid order expires or an unconfirmed payment is cancelled "
        "(default: %(default)s)",
    )
    options = parser.parse_args()
    fake = FakeSatim(host=options.host, port=options.port, timeout=options.timeout)
    try:
        fake.serve_forever()
    except OSError as error:
        parser.exit(1, f"Cannot listen on {options.host}:{options.port}: {error}\n")


if __name__ == "__main__":
    main()
