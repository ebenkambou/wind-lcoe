"""Charts: tornado, spider and CAPEX x capacity factor heatmap.

Static PNG output. Colours follow a validated palette: a diverging blue/red pair
for "lowers / raises the LCOE", categorical slots in fixed order for the spider
lines, and a single-hue blue ramp for the heatmap magnitude.
"""

from __future__ import annotations

from pathlib import Path

import logging

import matplotlib

matplotlib.use("Agg")
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

from .defaults import BASE_CURRENCY, format_value  # noqa: E402
from .model import WindProject, lcoe  # noqa: E402

INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SURFACE = "#ffffff"
LOWER = "#257de0"  # diverging pole: input change lowers the LCOE
HIGHER = "#ec4647"  # diverging pole: input change raises the LCOE
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # categorical slots 1-4, fixed order
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

IRENA_NOTE = (
    "CAPEX and capacity factor: IRENA (2025), Renewable Power Generation Costs in 2024, "
    "global weighted averages for onshore wind.\n"
    "OPEX, lifetime and discount rate are example assumptions. Real terms, constant annual "
    "output, CAPEX at year 0."
)


def _style() -> None:
    plt.rcParams.update(
        {
            "font.family": ["Segoe UI", "DejaVu Sans"],
            "font.size": 10,
            "text.color": INK,
            "axes.edgecolor": AXIS,
            "axes.labelcolor": INK_2,
            "axes.linewidth": 0.8,
            "axes.facecolor": SURFACE,
            "figure.facecolor": SURFACE,
            "xtick.color": INK_2,
            "ytick.color": INK_2,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "xtick.major.pad": 6,
            "ytick.major.pad": 8,
            "savefig.dpi": 200,
            "savefig.facecolor": SURFACE,
        }
    )


def _source_note(currency: str) -> str:
    """IRENA sources apply only to the USD base case; otherwise costs come from the user."""
    if currency == BASE_CURRENCY:
        return IRENA_NOTE
    return (
        f"Costs entered by the user in {currency}. They are not converted from the IRENA "
        "figures in USD.\nReal terms, constant annual output, CAPEX at year 0."
    )


def _base_case_line(project: WindProject, cur: str) -> str:
    return (
        f"Base case: CAPEX {format_value('capex_per_kw', project.capex_per_kw, cur)}  ·  "
        f"OPEX {format_value('opex_per_kw_year', project.opex_per_kw_year, cur)}  ·  "
        f"CF {format_value('capacity_factor', project.capacity_factor, cur)}  ·  "
        f"{format_value('lifetime_years', project.lifetime_years, cur)}  ·  "
        f"real discount rate {format_value('discount_rate', project.discount_rate, cur)}"
    )


def _frame(fig, title: str, subtitle: str, note: str, top: float = 0.86, bottom: float = 0.17) -> None:
    fig.text(0.04, 0.955, title, fontsize=15, fontweight="semibold", color=INK, va="top")
    fig.text(0.04, 0.905, subtitle, fontsize=10, color=INK_2, va="top")
    fig.text(0.04, 0.03, note, fontsize=7.5, color=INK_2, va="bottom", linespacing=1.5)
    fig.subplots_adjust(left=0.17, right=0.95, top=top, bottom=bottom)


def _luminance(rgba) -> float:
    """WCAG relative luminance, to pick white or dark text on a coloured cell."""
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in rgba[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _clean_axes(ax, grid_axis: str) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def tornado_chart(
    table: pd.DataFrame, project: WindProject, swing: float, path: Path, currency: str = BASE_CURRENCY
) -> Path:
    cur = currency
    _style()
    fig, ax = plt.subplots(figsize=(10, 6))
    base = table["lcoe_base"].iloc[0]
    rows = table.iloc[::-1].reset_index(drop=True)  # largest range on top
    height = 0.56

    span = max(rows["lcoe_at_low"].max(), rows["lcoe_at_high"].max()) - min(
        rows["lcoe_at_low"].min(), rows["lcoe_at_high"].min()
    )
    pad = span * 0.02

    for y, row in rows.iterrows():
        for end, value in (("lcoe_at_low", "low_value"), ("lcoe_at_high", "high_value")):
            x_end = row[end]
            color = LOWER if x_end < base else HIGHER
            ax.barh(
                y, x_end - base, left=base, height=height, color=color,
                edgecolor=SURFACE, linewidth=2,
            )
            ha = "right" if x_end < base else "left"
            x_text = x_end - pad if x_end < base else x_end + pad
            ax.text(x_text, y + 0.05, f"{x_end:.1f}", ha=ha, va="bottom",
                    fontsize=10, color=INK, fontweight="semibold")
            ax.text(x_text, y + 0.02, format_value(row["field"], row[value], cur), ha=ha, va="top",
                    fontsize=8.5, color=INK_2)

    ax.vlines(base, -0.6, len(rows) - 0.58, color=INK, linewidth=1.2, zorder=3)
    ax.text(base, len(rows) - 0.32, f"Base case  {base:.1f} {cur}/MWh", ha="center", va="center",
            fontsize=9.5, color=INK, fontweight="semibold", zorder=4,
            bbox={"boxstyle": "round,pad=0.35", "fc": SURFACE, "ec": AXIS, "lw": 0.8})

    ax.set_yticks(range(len(rows)), rows["input"], fontsize=10.5, color=INK)
    ax.set_ylim(-0.6, len(rows) + 0.05)
    lo = min(rows["lcoe_at_low"].min(), rows["lcoe_at_high"].min())
    hi = max(rows["lcoe_at_low"].max(), rows["lcoe_at_high"].max())
    ax.set_xlim(lo - span * 0.16, hi + span * 0.16)
    ax.set_xlabel(f"LCOE ({cur}/MWh)")
    _clean_axes(ax, "x")

    ax.legend(
        handles=[Patch(color=LOWER, label="Lowers the LCOE"), Patch(color=HIGHER, label="Raises the LCOE")],
        loc="lower right", frameon=False, fontsize=9, labelcolor=INK_2, handlelength=1.2,
    )

    top_input = table["input"].iloc[0]
    _frame(
        fig,
        f"{top_input} is the largest driver of wind LCOE in this case",
        f"Each input moved alone by ±{swing:.0%}; bars show the LCOE at the low and high value.\n"
        + _base_case_line(project, cur),
        _source_note(cur),
        top=0.80,
    )
    fig.savefig(path)
    plt.close(fig)
    return path


def _spread_labels(ys: list[float], min_gap: float) -> list[float]:
    """Nudge end labels apart so they never overlap, keeping their order."""
    order = np.argsort(ys)
    placed = np.array(ys, dtype=float)[order]
    for i in range(1, len(placed)):
        placed[i] = max(placed[i], placed[i - 1] + min_gap)
    shift = (np.array(ys)[order].mean() - placed.mean())
    placed += shift
    out = np.empty_like(placed)
    out[order] = placed
    return list(out)


def spider_chart(table: pd.DataFrame, project: WindProject, path: Path, currency: str = BASE_CURRENCY) -> Path:
    cur = currency
    _style()
    fig, ax = plt.subplots(figsize=(10, 6))
    base = lcoe(project)
    fields = list(dict.fromkeys(table["field"]))

    ends_y, ends_label, ends_color = [], [], []
    for i, field in enumerate(fields):
        d = table[table["field"] == field].sort_values("input_change")
        x = d["input_change"] * 100
        ax.plot(x, d["lcoe"], color=SERIES[i], linewidth=2, zorder=3, solid_capstyle="round")
        ax.scatter(x, d["lcoe"], s=36, color=SERIES[i], edgecolor=SURFACE, linewidth=1.5, zorder=4)
        last = d.iloc[-1]
        ends_y.append(last["lcoe"])
        ends_label.append(f"{last['input']}  {last['lcoe_change']:+.0%}".replace("-", "\u2212"))
        ends_color.append(SERIES[i])

    ymin, ymax = table["lcoe"].min(), table["lcoe"].max()
    yr = ymax - ymin
    ax.set_ylim(ymin - yr * 0.08, ymax + yr * 0.08)
    for y_lab, y_end, text, color in zip(_spread_labels(ends_y, yr * 0.06), ends_y, ends_label, ends_color):
        ax.plot([30.6, 32.2], [y_end, y_lab], color=color, linewidth=1, zorder=2)
        ax.text(32.6, y_lab, text, va="center", fontsize=10, color=INK)

    ax.axhline(base, color=AXIS, linewidth=1, zorder=1)
    ax.scatter([0], [base], s=70, color=INK, edgecolor=SURFACE, linewidth=2, zorder=5)
    ax.annotate(f"Base case  {base:.1f} {cur}/MWh", (0, base), xytext=(6, base + (ymax - base) * 0.55),
                textcoords="data", ha="left", va="bottom", fontsize=9.5, color=INK,
                fontweight="semibold",
                arrowprops={"arrowstyle": "-", "color": INK_2, "lw": 0.8, "shrinkB": 6})

    ax.set_xlim(-32, 48)
    ticks = sorted(set(table["input_change"] * 100))
    ax.set_xticks(ticks, [f"{t:+.0f}%".replace("-", "\u2212") if t else "0" for t in ticks])
    ax.set_xlabel("Change in input from base case")
    ax.set_ylabel(f"LCOE ({cur}/MWh)")
    ax.spines["left"].set_visible(False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.text(32.6, max(_spread_labels(ends_y, yr * 0.06)) + yr * 0.07, "LCOE change at +30%",
            ha="left", va="center", fontsize=8.5, color=INK_2)

    _frame(
        fig,
        "How the LCOE responds to each input",
        "Each input moved alone from \u221230% to +30%. The capacity factor curve bends because "
        "the LCOE varies with 1 / CF.\n" + _base_case_line(project, cur),
        _source_note(cur),
        top=0.80,
    )
    fig.subplots_adjust(left=0.09, right=0.97)
    fig.savefig(path)
    plt.close(fig)
    return path


def heatmap_chart(
    grid: pd.DataFrame,
    project: WindProject,
    path: Path,
    capex_range_note: tuple[float, float] | None = None,
    currency: str = BASE_CURRENCY,
) -> Path:
    cur = currency
    _style()
    fig, ax = plt.subplots(figsize=(10, 6.4))
    capex = np.array(grid.columns, dtype=float)
    cf = np.array(grid.index, dtype=float)
    values = grid.to_numpy()

    cmap = LinearSegmentedColormap.from_list("blue_ramp", BLUE_RAMP)
    dx, dy = np.diff(capex).mean(), np.diff(cf).mean()
    x_edges = np.append(capex - dx / 2, capex[-1] + dx / 2)
    y_edges = np.append(cf - dy / 2, cf[-1] + dy / 2)
    mesh = ax.pcolormesh(x_edges, y_edges, values, cmap=cmap, edgecolors=SURFACE, linewidth=2)

    is_base = np.isclose(capex[None, :], project.capex_per_kw) & np.isclose(
        cf[:, None], project.capacity_factor
    )
    for i, y in enumerate(cf):
        for j, x in enumerate(capex):
            v = values[i, j]
            text_color = SURFACE if _luminance(mesh.to_rgba(v)) < 0.36 else INK
            ax.text(x, y, f"{v:,.1f}" if is_base[i, j] else f"{v:,.0f}", ha="center", va="center",
                    fontsize=10 if is_base[i, j] else 9.5, color=text_color,
                    fontweight="bold" if is_base[i, j] else "normal")
            if is_base[i, j]:
                ax.add_patch(Rectangle((x - dx / 2, y - dy / 2), dx, dy, fill=False,
                                       edgecolor=INK, linewidth=2.2, zorder=5))

    if capex_range_note:
        p5, p95 = (min(max(v, x_edges[0]), x_edges[-1]) for v in capex_range_note)
        y_br = y_edges[-1] + dy * 0.18
        ax.plot([p5, p5, p95, p95], [y_br - dy * 0.08, y_br, y_br, y_br - dy * 0.08],
                color=INK_2, linewidth=1, clip_on=False)
        ax.text((p5 + p95) / 2, y_br + dy * 0.06,
                f"IRENA 2024 range of installed cost, 5th–95th percentile "
                f"({capex_range_note[0]:,.0f}–{capex_range_note[1]:,.0f} USD/kW)",
                ha="center", va="bottom", fontsize=8.5, color=INK_2, clip_on=False)

    ax.set_xticks(capex, [f"{c:,.0f}" for c in capex])
    ax.set_yticks(cf, [f"{c:.0%}" for c in cf])
    ax.set_xlabel(f"CAPEX ({cur}/kW)")
    ax.set_ylabel("Capacity factor")
    for side in ax.spines.values():
        side.set_visible(False)
    ax.set_xlim(x_edges[0], x_edges[-1])
    ax.set_ylim(y_edges[0], y_edges[-1])

    # No colour bar: every cell carries its value, which is more precise than a legend.

    _frame(
        fig,
        "LCOE across CAPEX and capacity factor",
        f"Values in {cur}/MWh. Outlined cell: base case ({lcoe(project):,.1f}). "
        "Other inputs held at the base case: "
        f"OPEX {format_value('opex_per_kw_year', project.opex_per_kw_year, cur)}, "
        f"{format_value('lifetime_years', project.lifetime_years, cur)}, "
        f"real discount rate {format_value('discount_rate', project.discount_rate, cur)}.",
        _source_note(cur),
        top=0.80 if capex_range_note else 0.84,
        bottom=0.16,
    )
    fig.subplots_adjust(left=0.09, right=0.98)
    fig.savefig(path)
    plt.close(fig)
    return path
