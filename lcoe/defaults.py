"""Base case inputs, each with its source or its status as an assumption.

IRENA (2025), Renewable Power Generation Costs in 2024, International Renewable
Energy Agency, Abu Dhabi. Figures are global weighted averages for onshore wind
projects commissioned in 2024.
https://www.irena.org/Publications/2025/Jun/Renewable-Power-Generation-Costs-in-2024
"""

from .model import WindProject

BASE_CASE = WindProject(
    capacity_mw=50,  # assumption: size of the example project (does not change the LCOE)
    capex_per_kw=1041,  # IRENA 2024: global weighted average total installed cost
    opex_per_kw_year=40,  # assumption: within IRENA 2024 country range of 20-93 USD/kW/yr
    capacity_factor=0.34,  # IRENA 2024: global weighted average for new onshore wind
    lifetime_years=25,  # assumption: common economic lifetime for onshore wind
    discount_rate=0.07,  # assumption: real discount rate (WACC), illustrative only
)

# Reference value to compare against (not an input of the model).
IRENA_2024_ONSHORE_LCOE_USD_PER_MWH = 34  # IRENA 2024: USD 0.034/kWh, global weighted average

# IRENA 2024: 5th and 95th percentile of onshore wind total installed cost.
IRENA_2024_CAPEX_P5_P95_USD_PER_KW = (727, 2110)

LABELS = {
    "capex_per_kw": "CAPEX",
    "opex_per_kw_year": "OPEX",
    "capacity_factor": "Capacity factor",
    "lifetime_years": "Lifetime",
    "discount_rate": "Discount rate",
}


BASE_CURRENCY = "USD"  # currency of BASE_CASE and of the IRENA references


def format_value(field: str, value: float, currency: str = BASE_CURRENCY) -> str:
    """Human-readable input value with its unit."""
    if field == "capex_per_kw":
        return f"{value:,.0f} {currency}/kW"
    if field == "opex_per_kw_year":
        return f"{value:,.0f} {currency}/kW/yr"
    if field in ("capacity_factor", "discount_rate"):
        return f"{value:.1%}"
    if field == "lifetime_years":
        return f"{value:.0f} yr"
    return f"{value}"
