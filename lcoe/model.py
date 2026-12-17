"""Discounted levelised cost of energy (LCOE) for a wind project.

Conventions (see README, "Method"):
- Real terms: all costs in constant currency units, discount rate is a real rate.
- Currency-neutral: the LCOE comes out in the currency of CAPEX and OPEX.
- CAPEX is spent at t = 0 and is not discounted.
- OPEX and energy are constant and occur at the end of each year t = 1..N.
- LCOE is reported per MWh.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace

HOURS_PER_YEAR = 8760
KW_PER_MW = 1000


@dataclass(frozen=True)
class WindProject:
    """Inputs of the LCOE model. Units are part of each field name."""

    capacity_mw: float
    capex_per_kw: float
    opex_per_kw_year: float
    capacity_factor: float
    lifetime_years: int
    discount_rate: float

    def __post_init__(self) -> None:
        checks = {
            "capacity_mw must be > 0": self.capacity_mw > 0,
            "capex_per_kw must be >= 0": self.capex_per_kw >= 0,
            "opex_per_kw_year must be >= 0": self.opex_per_kw_year >= 0,
            "capacity_factor must be in (0, 1]": 0 < self.capacity_factor <= 1,
            "lifetime_years must be an integer >= 1": (
                isinstance(self.lifetime_years, int)
                and not isinstance(self.lifetime_years, bool)
                and self.lifetime_years >= 1
            ),
            "discount_rate must be > -1": self.discount_rate > -1,
        }
        errors = [msg for msg, ok in checks.items() if not ok]
        if errors:
            raise ValueError("; ".join(errors))

    def with_(self, **changes) -> "WindProject":
        """Copy of the project with some inputs changed (used by the sensitivity)."""
        return replace(self, **changes)

    def as_dict(self) -> dict:
        return asdict(self)


def annual_energy_mwh(project: WindProject) -> float:
    """Net annual energy in MWh: P x CF x 8760 h."""
    return project.capacity_mw * project.capacity_factor * HOURS_PER_YEAR


def total_capex(project: WindProject) -> float:
    return project.capex_per_kw * project.capacity_mw * KW_PER_MW


def annual_opex(project: WindProject) -> float:
    return project.opex_per_kw_year * project.capacity_mw * KW_PER_MW


def discount_factors(rate: float, years: int) -> list[float]:
    """1 / (1 + r)^t for t = 1..N."""
    return [(1 + rate) ** -t for t in range(1, years + 1)]


def lcoe_components(project: WindProject) -> dict[str, float]:
    """LCOE split into its CAPEX and OPEX parts, per MWh.

    LCOE = (CAPEX + sum_t OPEX/(1+r)^t) / (sum_t E/(1+r)^t)
    Both terms share the same denominator (discounted energy), so the split is exact.
    """
    factors = discount_factors(project.discount_rate, project.lifetime_years)
    discounted_energy = annual_energy_mwh(project) * sum(factors)
    discounted_opex = annual_opex(project) * sum(factors)
    capex_part = total_capex(project) / discounted_energy
    opex_part = discounted_opex / discounted_energy
    return {"capex": capex_part, "opex": opex_part, "total": capex_part + opex_part}


def lcoe(project: WindProject) -> float:
    """Discounted LCOE, in currency units per MWh."""
    return lcoe_components(project)["total"]


def capital_recovery_factor(rate: float, years: int) -> float:
    """CRF = r(1+r)^N / ((1+r)^N - 1); equals 1/N when r = 0.

    Turns a present-day investment into an equal annual payment over N years.
    """
    if rate == 0:
        return 1 / years
    growth = (1 + rate) ** years
    return rate * growth / (growth - 1)


def lcoe_closed_form(project: WindProject) -> float:
    """Same LCOE with the annuity shortcut: (CAPEX x CRF + OPEX) / E.

    Valid only because OPEX and energy are constant every year. Used as a check.
    """
    crf = capital_recovery_factor(project.discount_rate, project.lifetime_years)
    annual_cost = total_capex(project) * crf + annual_opex(project)
    return annual_cost / annual_energy_mwh(project)
