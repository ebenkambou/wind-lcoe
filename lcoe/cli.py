"""Command-line interface: python -m lcoe [options]."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from . import plots
from .defaults import (
    BASE_CASE,
    BASE_CURRENCY,
    IRENA_2024_CAPEX_P5_P95_USD_PER_KW,
    IRENA_2024_ONSHORE_LCOE_USD_PER_MWH,
    format_value,
)
from .model import WindProject, annual_energy_mwh, lcoe_components, total_capex
from .sensitivity import grid_axes, grid_table, nice_step, spider_table, tornado_table


def _percent(text: str) -> float:
    """Accept 7, 7% or 0.07 for a rate; return a fraction."""
    value = float(text.rstrip("%"))
    return value / 100 if value >= 1 or text.endswith("%") else value


def _currency(text: str) -> str:
    """Three-letter currency code, e.g. USD, MAD, EUR (ISO 4217 style)."""
    code = text.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", code):
        raise argparse.ArgumentTypeError(f"'{text}' is not a three-letter currency code (e.g. USD, MAD)")
    return code


_nice_step = nice_step  # kept for the existing tests


def build_parser() -> argparse.ArgumentParser:
    b = BASE_CASE
    p = argparse.ArgumentParser(
        prog="python -m lcoe",
        description="Discounted LCOE of a wind project, with sensitivity charts.",
        epilog=(
            "Costs are not converted between currencies. With --currency other than USD, "
            "give --capex and --opex in that currency."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--capacity", type=float, default=b.capacity_mw, help="installed capacity, MW")
    p.add_argument("--capex", type=float, default=None,
                   help=f"total installed cost per kW (base case: {b.capex_per_kw:g} USD/kW)")
    p.add_argument("--opex", type=float, default=None,
                   help=f"fixed O&M per kW and year (base case: {b.opex_per_kw_year:g} USD/kW/yr)")
    p.add_argument("--cf", type=_percent, default=b.capacity_factor, help="net capacity factor (0.34 or 34%%)")
    p.add_argument("--lifetime", type=int, default=b.lifetime_years, help="economic lifetime, years")
    p.add_argument("--rate", type=_percent, default=b.discount_rate, help="real discount rate (0.07 or 7%%)")
    p.add_argument("--currency", type=_currency, default=BASE_CURRENCY,
                   help="currency of --capex and --opex; used for all labels")
    p.add_argument("--swing", type=_percent, default=0.20, help="tornado swing around the base case")
    p.add_argument("--out", type=Path, default=None,
                   help="folder for charts and CSV files (default: outputs, or outputs/<currency>)")
    p.add_argument("--no-charts", action="store_true", help="print the result only")
    return p


def report(project: WindProject, currency: str = BASE_CURRENCY) -> str:
    cur = currency
    c = lcoe_components(project)
    rows = [
        ("Capacity", f"{project.capacity_mw:,.1f} MW"),
        ("CAPEX", format_value("capex_per_kw", project.capex_per_kw, cur)),
        ("OPEX", format_value("opex_per_kw_year", project.opex_per_kw_year, cur)),
        ("Capacity factor", format_value("capacity_factor", project.capacity_factor)),
        ("Lifetime", format_value("lifetime_years", project.lifetime_years)),
        ("Real discount rate", format_value("discount_rate", project.discount_rate)),
        None,
        ("Total CAPEX", f"{total_capex(project) / 1e6:,.1f} million {cur}"),
        ("Annual energy", f"{annual_energy_mwh(project):,.0f} MWh"),
        None,
        ("LCOE", f"{c['total']:.1f} {cur}/MWh"),
        ("  of which CAPEX", f"{c['capex']:.1f} {cur}/MWh ({c['capex'] / c['total']:.0%})"),
        ("  of which OPEX", f"{c['opex']:.1f} {cur}/MWh ({c['opex'] / c['total']:.0%})"),
    ]
    width = 52
    lines = ["Wind LCOE", "=" * width]
    for row in rows:
        lines.append("-" * width if row is None else f"  {row[0]:<20}{row[1]:>{width - 22}}")
    lines.append("=" * width)
    if cur == BASE_CURRENCY:
        lines += [
            "Reference: IRENA global weighted average LCOE of onshore wind in 2024",
            f"= {IRENA_2024_ONSHORE_LCOE_USD_PER_MWH} USD/MWh (other financing and O&M assumptions, see README).",
        ]
    else:
        lines.append(f"Costs as entered in {cur}; no currency conversion is applied.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cur = args.currency

    if cur != BASE_CURRENCY and (args.capex is None or args.opex is None):
        parser.error(
            f"with --currency {cur}, give --capex and --opex in {cur}: "
            f"the base case values are in {BASE_CURRENCY} and are not converted"
        )
    capex = BASE_CASE.capex_per_kw if args.capex is None else args.capex
    opex = BASE_CASE.opex_per_kw_year if args.opex is None else args.opex

    try:
        project = WindProject(args.capacity, capex, opex, args.cf, args.lifetime, args.rate)
    except ValueError as err:
        parser.error(str(err))

    print(report(project, cur))
    if args.no_charts:
        return 0

    out = args.out or (Path("outputs") if cur == BASE_CURRENCY else Path("outputs") / cur.lower())
    out.mkdir(parents=True, exist_ok=True)
    tornado = tornado_table(project, args.swing)
    spider = spider_table(project)

    # Grid centred on the base case so that the base case is one of the cells.
    capex_values, cf_values = grid_axes(project)
    grid = grid_table(project, capex_values, cf_values)

    tornado.round(4).to_csv(out / "tornado.csv", index=False)
    spider.round(4).to_csv(out / "spider.csv", index=False)
    grid.round(2).to_csv(out / "grid_capex_cf.csv")

    irena_range = IRENA_2024_CAPEX_P5_P95_USD_PER_KW if cur == BASE_CURRENCY else None
    written = [
        plots.tornado_chart(tornado, project, args.swing, out / "tornado.png", cur),
        plots.spider_chart(spider, project, out / "spider.png", cur),
        plots.heatmap_chart(grid, project, out / "heatmap_capex_cf.png", irena_range, cur),
    ]
    print("\nWritten:")
    for path in [*written, out / "tornado.csv", out / "spider.csv", out / "grid_capex_cf.csv"]:
        print(f"  {path}")
    return 0
