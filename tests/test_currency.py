import pytest

from lcoe.currency import RATES_2024, base_case_in, convert, per_usd
from lcoe.defaults import BASE_CASE
from lcoe.model import lcoe


def test_rates_match_their_sources():
    assert 1 / RATES_2024["EUR"].per_usd == pytest.approx(1.0824, abs=1e-4)  # ECB 2024 average
    assert RATES_2024["MAD"].per_usd == pytest.approx(9.9424, abs=1e-4)  # IMF 2024 average


def test_conversion_round_trip_and_unknown_currency():
    assert convert(100, "USD", "USD") == 100
    assert convert(convert(100, "USD", "MAD"), "MAD", "USD") == pytest.approx(100)
    assert convert(100, "EUR", "MAD") == pytest.approx(100 * 1.08238046875 * 9.94235921679198)
    assert convert(100, "USD", "XOF") is None
    assert per_usd("XOF") is None and base_case_in("XOF") is None


def test_lcoe_scales_with_the_rate():
    # Costs scale linearly, energy does not: the LCOE converts at the same rate.
    assert lcoe(base_case_in("MAD")) == pytest.approx(lcoe(BASE_CASE) * per_usd("MAD"))
