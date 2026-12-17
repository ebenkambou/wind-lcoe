"""Exchange rates used to express the base case in other currencies.

The base case is in 2024 US dollars (IRENA data for projects commissioned in
2024), so it is converted at the 2024 annual average rate, not at today's rate.
A converted case is the same average project expressed in another currency,
not an estimate of a project's cost in that country.
"""

from __future__ import annotations

from dataclasses import dataclass

from .defaults import BASE_CASE, BASE_CURRENCY
from .model import WindProject


@dataclass(frozen=True)
class Rate:
    per_usd: float  # units of the currency for 1 USD, 2024 annual average
    source: str
    url: str


RATES_2024 = {
    # ECB reference rate, annual average 2024: 1 EUR = 1.0824 USD (series EXR.A.USD.EUR.SP00.A).
    "EUR": Rate(1 / 1.08238046875, "ECB", "https://data.ecb.europa.eu/data/datasets/EXR/EXR.A.USD.EUR.SP00.A"),
    # IMF Exchange Rates dataset, Morocco, domestic currency per USD, period average 2024.
    "MAD": Rate(9.94235921679198, "IMF", "https://data.imf.org/en/datasets/IMF.STA:ER"),
}


def per_usd(currency: str) -> float | None:
    """Units of `currency` for 1 USD at the 2024 average rate; None if not available."""
    if currency == BASE_CURRENCY:
        return 1.0
    rate = RATES_2024.get(currency)
    return rate.per_usd if rate else None


def convert(amount: float, from_currency: str, to_currency: str) -> float | None:
    """Convert an amount between two supported currencies at 2024 average rates."""
    a, b = per_usd(from_currency), per_usd(to_currency)
    if a is None or b is None:
        return None
    return amount / a * b


def base_case_in(currency: str) -> WindProject | None:
    """The base case with CAPEX and OPEX expressed in `currency`; None if no rate."""
    factor = per_usd(currency)
    if factor is None:
        return None
    return BASE_CASE.with_(capex_per_kw=BASE_CASE.capex_per_kw * factor,
                           opex_per_kw_year=BASE_CASE.opex_per_kw_year * factor)
