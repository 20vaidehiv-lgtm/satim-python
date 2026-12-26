"""Dinars for people, centimes for SATIM. Never `float`: it cannot hold 0.10 exactly."""

from decimal import Decimal
from fractions import Fraction

from satim.errors import SatimValidationError


def to_centimes(amount: Decimal | int) -> int:
    """Convert dinars to centimes: `1500` gives `150000`, `Decimal("806.50")` gives `80650`."""
    if isinstance(amount, bool) or not isinstance(amount, Decimal | int):
        raise SatimValidationError(
            f"amount must be a Decimal or an int, not {type(amount).__name__}: "
            'write Decimal("806.50"), not 806.50'
        )
    if isinstance(amount, int):
        return amount * 100
    if not amount.is_finite():
        raise SatimValidationError(f"amount is not a number: {amount}")
    centimes = Fraction(amount) * 100  # exact, unlike Decimal which rounds to its context
    if centimes.denominator != 1:
        raise SatimValidationError(f"amount has more than 2 decimals: {amount}")
    return int(centimes)


def from_centimes(centimes: int) -> Decimal:
    """Convert centimes to dinars: `80650` gives `Decimal("806.50")`."""
    return Decimal(f"{centimes}e-2")
