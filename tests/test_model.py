import math

import pytest

from lcoe.defaults import BASE_CASE
from lcoe.model import (
    WindProject,
    annual_energy_mwh,
    capital_recovery_factor,
    lcoe,
    lcoe_closed_form,
    lcoe_components,
)
from lcoe.sensitivity import grid_table, spider_table, tornado_table


def test_annual_energy():
    # 50 MW x 0.34 x 8760 h = 148 920 MWh
    assert annual_energy_mwh(BASE_CASE) == pytest.approx(148_920)


def test_hand_calculation_one_year():
    # 1 MW, 1 year, r = 10 %: CAPEX 1 000 000 USD, OPEX 50 000 USD, E = 8760 MWh at CF 1
    # LCOE = (1e6 + 5e4/1.1) / (8760/1.1)
    p = WindProject(1, 1000, 50, 1.0, 1, 0.10)
    expected = (1_000_000 + 50_000 / 1.1) / (8760 / 1.1)
    assert lcoe(p) == pytest.approx(expected)


def test_loop_matches_annuity_formula():
    for rate in (0.0, 0.03, 0.07, 0.12):
        for years in (1, 10, 25, 30):
            p = BASE_CASE.with_(discount_rate=rate, lifetime_years=years)
            assert lcoe(p) == pytest.approx(lcoe_closed_form(p), rel=1e-12)


def test_crf_limits():
    assert capital_recovery_factor(0.0, 20) == pytest.approx(1 / 20)
    assert capital_recovery_factor(0.07, 25) == pytest.approx(0.085811, abs=1e-6)


def test_components_add_up():
    c = lcoe_components(BASE_CASE)
    assert c["capex"] + c["opex"] == pytest.approx(c["total"])


def test_capacity_does_not_change_lcoe():
    # All costs scale with capacity, so the LCOE is size-independent in this model.
    assert lcoe(BASE_CASE.with_(capacity_mw=5)) == pytest.approx(lcoe(BASE_CASE))


def test_directions():
    base = lcoe(BASE_CASE)
    assert lcoe(BASE_CASE.with_(capex_per_kw=1200)) > base
    assert lcoe(BASE_CASE.with_(opex_per_kw_year=50)) > base
    assert lcoe(BASE_CASE.with_(capacity_factor=0.40)) < base
    assert lcoe(BASE_CASE.with_(discount_rate=0.09)) > base
    assert lcoe(BASE_CASE.with_(lifetime_years=30)) < base


@pytest.mark.parametrize(
    "changes",
    [
        {"capacity_factor": 0},
        {"capacity_factor": 1.2},
        {"lifetime_years": 0},
        {"lifetime_years": 2.5},
        {"lifetime_years": True},
        {"capex_per_kw": -1},
        {"discount_rate": -1},
    ],
)
def test_invalid_inputs_rejected(changes):
    with pytest.raises(ValueError):
        BASE_CASE.with_(**changes)


def test_tornado_is_sorted_and_centred():
    df = tornado_table(BASE_CASE, swing=0.2)
    assert list(df["range"]) == sorted(df["range"], reverse=True)
    assert math.isclose(df["lcoe_base"].iloc[0], lcoe(BASE_CASE))


def test_spider_passes_through_base():
    df = spider_table(BASE_CASE)
    at_zero = df[df["input_change"] == 0]
    assert at_zero["lcoe_change"].abs().max() < 1e-12


def test_grid_shape_and_corner():
    df = grid_table(BASE_CASE, [800, 1200], [0.3, 0.4])
    assert df.shape == (2, 2)
    assert df.loc[0.3, 1200] == pytest.approx(
        lcoe(BASE_CASE.with_(capex_per_kw=1200, capacity_factor=0.3))
    )
