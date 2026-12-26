from decimal import Decimal, localcontext
from typing import Any

import pytest

from satim import SatimValidationError
from satim.money import from_centimes, to_centimes


@pytest.mark.parametrize(
    ("dinars", "centimes"),
    [
        (1500, 150000),
        (Decimal("806.5"), 80650),
        (Decimal("806.50"), 80650),
        (Decimal("0.01"), 1),
        (Decimal("1E+3"), 100000),
    ],
)
def test_dinars_to_centimes(dinars: Decimal | int, centimes: int) -> None:
    assert to_centimes(dinars) == centimes


@pytest.mark.parametrize("amount", [806.5, "806.50", True, None])
def test_only_int_and_decimal_are_accepted(amount: Any) -> None:
    with pytest.raises(SatimValidationError, match="must be a Decimal or an int"):
        to_centimes(amount)


@pytest.mark.parametrize("amount", ["0.001", "1.00000000000000000000000000000000001"])
def test_a_fraction_of_a_centime_is_never_rounded(amount: str) -> None:
    with pytest.raises(SatimValidationError, match="more than 2 decimals"):
        to_centimes(Decimal(amount))


@pytest.mark.parametrize("amount", ["NaN", "Infinity"])
def test_not_a_number(amount: str) -> None:
    with pytest.raises(SatimValidationError, match="not a number"):
        to_centimes(Decimal(amount))


def test_centimes_to_dinars_do_not_depend_on_the_decimal_context() -> None:
    with localcontext() as context:
        context.prec = 3
        assert str(from_centimes(123456789)) == "1234567.89"
        assert to_centimes(Decimal("1234567.89")) == 123456789
