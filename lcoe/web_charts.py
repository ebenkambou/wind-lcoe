"""Interactive Altair charts for the web app.

Same data, palette and reading as the static PNG charts in plots.py, with
hover tooltips. Each function returns an Altair chart; nothing is rendered here.
"""

from __future__ import annotations

import altair as alt
import pandas as pd

from .defaults import BASE_CURRENCY, LABELS, format_value
from .model import WindProject, lcoe
from .palette import (
    AXIS, BLUE_RAMP, GRID, HIGHER, INK, INK_2, LOWER, SERIES, SURFACE, hex_to_rgb, luminance,
)
from .sensitivity import SPIDER_FIELDS

FONT = '"Source Sans 3", "Source Sans Pro", "Segoe UI", sans-serif'


def _style(chart: alt.TopLevelMixin, right: int = 8) -> alt.TopLevelMixin:
    return (
        chart.configure(font=FONT, background="transparent",
                        padding={"left": 4, "right": right, "top": 18, "bottom": 4})
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=INK_2, titleColor=INK_2, labelFontSize=12, titleFontSize=12,
            titleFontWeight="normal", gridColor=GRID, domainColor=AXIS, tickColor=AXIS,
            labelPadding=6, titlePadding=12,
        )
        .configure_legend(
            orient="top", direction="horizontal", labelColor=INK, labelFontSize=12.5,
            symbolSize=110, symbolStrokeWidth=0, columnPadding=20, padding=0, offset=14,
        )
        .configure_text(font=FONT)
    )


def _num(value: float) -> str:
    return f"{value:,.1f}"


def tornado(table: pd.DataFrame, project: WindProject, swing: float, currency: str = BASE_CURRENCY) -> alt.Chart:
    """LCOE when each input is moved by -swing and +swing, sorted by influence."""
    base = lcoe(project)
    order = list(table["input"])
    rows = []
    for _, r in table.iterrows():
        for side, value_key, lcoe_key in (("-", "low_value", "lcoe_at_low"), ("+", "high_value", "lcoe_at_high")):
            value = r[lcoe_key]
            rows.append({
                "input": r["input"],
                "case": f"{r['input']} {side}{swing:.0%}",
                "input_value": format_value(r["field"], r[value_key], currency),
                "lcoe": value,
                "lcoe_label": _num(value),
                "change": f"{value / base - 1:+.1%}",
                "effect": "Lowers the LCOE" if value < base else "Raises the LCOE",
                "base": base,
            })
    data = pd.DataFrame(rows)
    span = max(data["lcoe"].max() - base, base - data["lcoe"].min(), 1e-9)
    domain = [base - span * 1.22, base + span * 1.22]

    y = alt.Y("input:N", sort=order, title=None,
              axis=alt.Axis(domain=False, ticks=False, labelFontSize=13, labelColor=INK, labelPadding=12))
    x_title = f"LCOE ({currency}/MWh)"
    tooltip = [
        alt.Tooltip("case:N", title="Input"),
        alt.Tooltip("input_value:N", title="Value"),
        alt.Tooltip("lcoe:Q", title=x_title, format=",.1f"),
        alt.Tooltip("change:N", title="vs base case"),
    ]
    bars = alt.Chart(data).mark_bar(cornerRadius=3, height={"band": 0.62}, stroke=SURFACE, strokeWidth=2).encode(
        x=alt.X("base:Q", scale=alt.Scale(domain=domain, nice=False, zero=False), title=x_title,
                axis=alt.Axis(format=",.0f", grid=True, tickCount=6, domain=False, ticks=False)),
        x2="lcoe:Q",
        y=y,
        color=alt.Color("effect:N", title=None,
                        scale=alt.Scale(domain=["Lowers the LCOE", "Raises the LCOE"], range=[LOWER, HIGHER])),
        tooltip=tooltip,
    )
    labels_low = alt.Chart(data).transform_filter("datum.lcoe < datum.base").mark_text(
        align="right", dx=-7, fontSize=12.5, color=INK).encode(x="lcoe:Q", y=y, text="lcoe_label:N")
    labels_high = alt.Chart(data).transform_filter("datum.lcoe >= datum.base").mark_text(
        align="left", dx=7, fontSize=12.5, color=INK).encode(x="lcoe:Q", y=y, text="lcoe_label:N")
    rule = alt.Chart(pd.DataFrame({"base": [base]})).mark_rule(color=INK, strokeWidth=1.4).encode(x="base:Q")
    rule_label = alt.Chart(pd.DataFrame({"base": [base], "text": [f"Base case {_num(base)}"]})).mark_text(
        dy=-10, fontSize=12.5, fontWeight=600, color=INK, baseline="bottom",
    ).encode(x="base:Q", y=alt.value(0), text="text:N")

    chart = alt.layer(bars, rule, labels_low, labels_high, rule_label).properties(height=56 * len(order) + 10)
    return _style(chart)


def _spread(values: list[float], gap: float) -> list[float]:
    """Move label positions apart by at least `gap`, keeping their order."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    placed = [0.0] * len(values)
    last = None
    for i in order:
        y = values[i] if last is None else max(values[i], last + gap)
        placed[i] = last = y
    shift = (sum(placed) - sum(values)) / len(values)  # recentre the group
    return [p - shift for p in placed]


def spider(table: pd.DataFrame, project: WindProject, currency: str = BASE_CURRENCY) -> alt.Chart:
    """LCOE against the relative change of each input, one line per input."""
    base = lcoe(project)
    labels = [LABELS[f] for f in SPIDER_FIELDS]
    data = table.copy()
    data["value_label"] = [format_value(f, v, currency) for f, v in zip(data["field"], data["input_value"])]
    y_title = f"LCOE ({currency}/MWh)"
    height = 380
    lo, hi = data["lcoe"].min(), data["lcoe"].max()
    pad = (hi - lo) * 0.08 or 1
    domain = [lo - pad, hi + pad]

    # Lines are named at their right end, so no legend.
    color = alt.Color("input:N", legend=None, scale=alt.Scale(domain=labels, range=SERIES), sort=labels)
    x = alt.X("input_change:Q", title="Change in input",
              scale=alt.Scale(domain=[data["input_change"].min(), data["input_change"].max()], nice=False),
              axis=alt.Axis(format="+.0%", values=sorted(data["input_change"].unique()), grid=False,
                            domain=True, ticks=False, labelExpr="datum.value == 0 ? '0%' : datum.label"))
    y = alt.Y("lcoe:Q", title=y_title, scale=alt.Scale(domain=domain, zero=False, nice=False),
              axis=alt.Axis(format=",.0f", tickCount=6, domain=False, ticks=False))

    lines = alt.Chart(data).mark_line(strokeWidth=2.2, strokeCap="round").encode(x=x, y=y, color=color)
    points = alt.Chart(data).mark_point(filled=True, size=58, stroke=SURFACE, strokeWidth=1.5, opacity=1).encode(
        x=x, y=y, color=color)

    hover = alt.selection_point(fields=["input_change"], nearest=True, on="pointerover", empty=False,
                                clear="pointerout")
    wide = data.pivot_table(index="input_change", columns="input", values="lcoe").reset_index()
    tooltip = [alt.Tooltip("input_change:Q", title="Change in input", format="+.0%")] + [
        alt.Tooltip(f"{label}:Q", title=f"{label} → LCOE", format=",.1f") for label in labels
    ]
    selectors = alt.Chart(wide).mark_rule(strokeWidth=28, opacity=0).encode(x=x, tooltip=tooltip).add_params(hover)
    crosshair = alt.Chart(wide).mark_rule(color=AXIS, strokeWidth=1).encode(x=x).transform_filter(hover)

    base_rule = alt.Chart(pd.DataFrame({"lcoe": [base]})).mark_rule(color=AXIS, strokeDash=[4, 3]).encode(y="lcoe:Q")
    base_point = alt.Chart(pd.DataFrame({"input_change": [0.0], "lcoe": [base],
                                         "text": [f"Base case {_num(base)}"]}))
    base_dot = base_point.mark_point(filled=True, size=90, color=INK, stroke=SURFACE, strokeWidth=2, opacity=1).encode(
        x=x, y=y)
    base_text = alt.Chart(pd.DataFrame({"input_change": [data["input_change"].min()], "lcoe": [base],
                                        "text": [f"Base case {_num(base)}"]})).mark_text(
        align="left", dx=2, dy=-8, fontSize=12.5, fontWeight=600, color=INK, baseline="bottom").encode(
        x=x, y=y, text="text:N")

    # Direct labels at the right end of each line, pushed apart so they never overlap.
    last = data[data["input_change"] == data["input_change"].max()].set_index("input").reindex(labels)
    gap = (domain[1] - domain[0]) * 16 / height
    ends = pd.DataFrame({
        "input": labels,
        "input_change": last["input_change"].to_numpy(),
        "lcoe": last["lcoe"].to_numpy(),
        "label_y": _spread(list(last["lcoe"]), gap),
    })
    ends["text"] = [f"{name}  {_num(v)}" for name, v in zip(ends["input"], ends["lcoe"])]
    end_labels = alt.Chart(ends).mark_text(align="left", dx=12, fontSize=12.5, color=INK).encode(
        x=x, y=alt.Y("label_y:Q", title=y_title, scale=alt.Scale(domain=domain, zero=False, nice=False)), text="text:N")

    chart = alt.layer(base_rule, crosshair, lines, points, base_dot, base_text, end_labels, selectors).properties(height=height)
    return _style(chart, right=150)


def heatmap(grid: pd.DataFrame, project: WindProject, currency: str = BASE_CURRENCY) -> alt.Chart:
    """LCOE for every CAPEX x capacity factor pair, base case outlined."""
    capex = [float(c) for c in grid.columns]
    cf = [float(i) for i in grid.index]
    lo, hi = float(grid.min().min()), float(grid.max().max())
    rows = []
    for c in cf:
        for k in capex:
            v = float(grid.loc[c, k])
            t = 0 if hi == lo else (v - lo) / (hi - lo)
            shade = BLUE_RAMP[min(int(t * len(BLUE_RAMP)), len(BLUE_RAMP) - 1)]
            is_base = abs(k - project.capex_per_kw) < 1e-6 and abs(c - project.capacity_factor) < 1e-6
            rows.append({
                "capex": f"{k:,.0f}", "cf": f"{c:.0%}", "lcoe": v,
                "text": f"{v:,.1f}" if is_base else f"{v:,.0f}",
                "ink": SURFACE if luminance(hex_to_rgb(shade)) < 0.36 else INK,
                "is_base": is_base,
            })
    data = pd.DataFrame(rows)
    x_order = [f"{k:,.0f}" for k in capex]
    y_order = [f"{c:.0%}" for c in reversed(cf)]
    x = alt.X("capex:O", sort=x_order, title=f"CAPEX ({currency}/kW)",
              axis=alt.Axis(labelAngle=0, domain=False, ticks=False, orient="top"))
    y = alt.Y("cf:O", sort=y_order, title="Capacity factor", axis=alt.Axis(domain=False, ticks=False))
    title = f"LCOE ({currency}/MWh)"
    tooltip = [alt.Tooltip("capex:N", title=f"CAPEX ({currency}/kW)"), alt.Tooltip("cf:N", title="Capacity factor"),
               alt.Tooltip("lcoe:Q", title=title, format=",.1f")]

    cells = alt.Chart(data).mark_rect(cornerRadius=3, stroke=SURFACE, strokeWidth=2).encode(
        x=x, y=y, color=alt.Color("lcoe:Q", legend=None, scale=alt.Scale(range=BLUE_RAMP, domain=[lo, hi], type="quantize")),
        tooltip=tooltip)
    # Text colour follows the cell shade (WCAG luminance); one layer per colour keeps
    # the cell colour scale unshared.
    def _labels(selected: str, **mark) -> alt.Chart:
        return alt.Chart(data).transform_filter(selected).mark_text(**mark).encode(
            x=x, y=y, text="text:N", tooltip=tooltip)

    text = alt.layer(*(
        _labels(f"datum.ink == '{ink}' && {'' if base else '!'}datum.is_base", color=ink,
                fontSize=13.5 if base else 12.5, fontWeight=700 if base else 400)
        for ink in (INK, SURFACE) for base in (False, True)
    ))
    outline = alt.Chart(data).transform_filter("datum.is_base").mark_rect(
        filled=False, stroke=INK, strokeWidth=2.5, cornerRadius=3).encode(x=x, y=y)
    chart = alt.layer(cells, text, outline).properties(width="container", height=44 * len(cf))
    return _style(chart)
