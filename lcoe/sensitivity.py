"""One-at-a-time sensitivity of the LCOE to its inputs.

Each input is moved alone while all others stay at the base case. This shows
which input matters most, but it ignores interactions between inputs; the
CAPEX x capacity factor grid covers the most important interaction.
"""

from __future__ import annotations

import pandas as pd

from .defaults import LABELS
from .model import WindProject, lcoe

TORNADO_FIELDS = list(LABELS)
SPIDER_FIELDS = ["capex_per_kw", "opex_per_kw_year", "capacity_factor", "discount_rate"]


def _scaled(project: WindProject, field: str, factor: float) -> WindProject:
    value = getattr(project, field) * factor
    if field == "lifetime_years":
        value = max(1, round(value))
    if field == "capacity_factor":
        value = min(value, 1.0)
    return project.with_(**{field: value})


def tornado_table(project: WindProject, swing: float = 0.20) -> pd.DataFrame:
    """LCOE when each input is set to -swing and +swing around the base case."""
    if not 0 < swing < 1:
        raise ValueError("swing must be between 0 and 1 (e.g. 0.2 for +/-20 %)")
    base = lcoe(project)
    rows = []
    for field in TORNADO_FIELDS:
        low, high = _scaled(project, field, 1 - swing), _scaled(project, field, 1 + swing)
        rows.append(
            {
                "field": field,
                "input": LABELS[field],
                "base_value": getattr(project, field),
                "low_value": getattr(low, field),
                "high_value": getattr(high, field),
                "lcoe_at_low": lcoe(low),
                "lcoe_at_high": lcoe(high),
                "lcoe_base": base,
            }
        )
    df = pd.DataFrame(rows)
    df["range"] = (df["lcoe_at_high"] - df["lcoe_at_low"]).abs()
    return df.sort_values("range", ascending=False, ignore_index=True)


def spider_table(
    project: WindProject,
    changes: tuple[float, ...] = (-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3),
) -> pd.DataFrame:
    """LCOE for a range of relative changes of each input (long format)."""
    base = lcoe(project)
    rows = []
    for field in SPIDER_FIELDS:
        for change in changes:
            p = _scaled(project, field, 1 + change)
            value = lcoe(p)
            rows.append(
                {
                    "field": field,
                    "input": LABELS[field],
                    "input_change": change,
                    "input_value": getattr(p, field),
                    "lcoe": value,
                    "lcoe_change": value / base - 1,
                }
            )
    return pd.DataFrame(rows)


def grid_table(
    project: WindProject,
    capex_values: list[float],
    cf_values: list[float],
) -> pd.DataFrame:
    """LCOE for every CAPEX x capacity factor pair (rows: CF, columns: CAPEX)."""
    data = {
        capex: [lcoe(project.with_(capex_per_kw=capex, capacity_factor=cf)) for cf in cf_values]
        for capex in capex_values
    }
    df = pd.DataFrame(data, index=cf_values)
    df.index.name = "capacity_factor"
    df.columns.name = "capex_per_kw"
    return df
