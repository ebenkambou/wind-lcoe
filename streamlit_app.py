"""Web app for the wind LCOE calculator: streamlit run streamlit_app.py"""

from __future__ import annotations

import re

import pandas as pd
import streamlit as st

from lcoe import web_charts
from lcoe.defaults import (
    BASE_CASE,
    BASE_CURRENCY,
    IRENA_2024_CAPEX_P5_P95_USD_PER_KW,
    IRENA_2024_ONSHORE_LCOE_USD_PER_MWH,
    LABELS,
    format_value,
)
from lcoe.model import WindProject, annual_energy_mwh, annual_opex, lcoe, lcoe_components, total_capex
from lcoe.sensitivity import grid_axes, grid_table, spider_table, tornado_table

REPO_URL = "https://github.com/ebenkambou/wind-lcoe"
IRENA_URL = "https://www.irena.org/Publications/2025/Jun/Renewable-Power-Generation-Costs-in-2024"

st.set_page_config(page_title="Wind LCOE calculator", page_icon="🌬️", layout="wide",
                   initial_sidebar_state="auto")

CSS = """
<style>
#MainMenu, [data-testid="stDecoration"], footer {display: none !important;}
[data-testid="stHeader"] {background: transparent;}
.block-container {max-width: 1180px; padding-top: 2.6rem; padding-bottom: 3rem;}
html, body, [class*="css"] {font-feature-settings: "tnum" 1;}
h1, h2, h3 {letter-spacing: -0.015em;}

.eyebrow {font-size: .78rem; letter-spacing: .09em; text-transform: uppercase; color: #666; font-weight: 600;
          margin: 0 0 .35rem 0;}
.title {font-size: 2.15rem; font-weight: 650; color: #191919; letter-spacing: -0.025em; line-height: 1.15;
        margin: 0 0 .5rem 0;}
.lede {font-size: 1.02rem; color: #555; max-width: 720px; line-height: 1.55; margin: 0 0 1.8rem 0;}

.kpis {display: grid; grid-template-columns: 1.35fr 1fr 1fr 1fr; gap: 14px; margin-bottom: .9rem;}
@media (max-width: 1000px) {.kpis {grid-template-columns: 1fr 1fr;}}
@media (max-width: 560px) {.kpis {grid-template-columns: 1fr;}}
.kpi {border: 1px solid #e7e7e7; border-radius: 12px; padding: 18px 20px 16px; background: #fff;
      display: flex; flex-direction: column; gap: 6px; min-width: 0;}
.kpi.main {background: #f6f9fe; border-color: #d7e6fb;}
.kpi .label {font-size: .8rem; color: #666; font-weight: 600; letter-spacing: .02em;}
.kpi .value {font-size: 1.7rem; font-weight: 650; color: #191919; letter-spacing: -0.02em; line-height: 1.1;
             font-variant-numeric: tabular-nums; white-space: nowrap;}
.kpi.main .value {font-size: 2.6rem;}
.kpi .unit {font-size: .95rem; font-weight: 500; color: #666; margin-left: 4px; letter-spacing: 0;}
.kpi .sub {font-size: .84rem; color: #666; line-height: 1.4;}
.split {display: flex; height: 8px; border-radius: 4px; overflow: hidden; gap: 2px; margin: 4px 0 2px;}
.split .capex {background: #257de0;} .split .opex {background: #9dc8f7;}
.legend-dot {display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 5px;
             vertical-align: 0;}

.ref {font-size: .86rem; color: #666; margin: .2rem 0 1.6rem 0; line-height: 1.5;}
.ref b {color: #191919; font-weight: 600;}
.takeaway {font-size: 1rem; color: #191919; line-height: 1.55; margin: .6rem 0 .2rem 0; max-width: 820px;}
.note {font-size: .82rem; color: #666; line-height: 1.5; margin-top: .2rem;}
.side-title {font-size: 1.05rem; font-weight: 650; color: #191919; margin: 0;}
.side-sub {font-size: .8rem; color: #666; margin: .1rem 0 .4rem 0;}
.side-h {font-size: .72rem; letter-spacing: .09em; text-transform: uppercase; color: #666; font-weight: 600;
         margin: 1.1rem 0 .1rem 0;}
.foot {border-top: 1px solid #e7e7e7; margin-top: 2.4rem; padding-top: 1rem; font-size: .8rem; color: #666;}
.foot a, .ref a, .note a {color: #1757ac; text-decoration: none;}
.foot a:hover, .ref a:hover, .note a:hover {text-decoration: underline;}
.h {font-size: 1.02rem; font-weight: 650; color: #191919; margin: 1.5rem 0 .55rem 0; letter-spacing: -0.01em;}
.body {font-size: .95rem; color: #333; line-height: 1.6;}
.body a {color: #1757ac; text-decoration: none;} .body a:hover {text-decoration: underline;}
ul.list {margin: .6rem 0 0 1.1rem; padding: 0;} ul.list li {font-size: .95rem; color: #333; line-height: 1.55;
  margin-bottom: .3rem;}
table.inputs {width: 100%; border-collapse: collapse; font-size: .9rem; margin-top: .2rem;}
table.inputs th {text-align: left; font-weight: 600; color: #666; font-size: .78rem; letter-spacing: .03em;
  border-bottom: 1px solid #e7e7e7; padding: 6px 10px 8px 0;}
table.inputs td {border-bottom: 1px solid #f0f0f0; padding: 9px 10px 9px 0; color: #191919; vertical-align: top;}
table.inputs .num {white-space: nowrap; font-variant-numeric: tabular-nums;}
table.inputs td.src {color: #666;}
[data-testid="stMarkdownContainer"] .katex {font-size: 1.12em;}
.stTabs [data-baseweb="tab-list"] {gap: 1.6rem;}
.stTabs [data-baseweb="tab"] {padding-left: 0; padding-right: 0; font-weight: 600;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

DEFAULTS = {
    "currency": BASE_CURRENCY,
    "capacity": float(BASE_CASE.capacity_mw),
    "capex": float(BASE_CASE.capex_per_kw),
    "opex": float(BASE_CASE.opex_per_kw_year),
    "cf": BASE_CASE.capacity_factor * 100,
    "lifetime": int(BASE_CASE.lifetime_years),
    "rate": BASE_CASE.discount_rate * 100,
}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)


def reset() -> None:
    for key, value in DEFAULTS.items():
        st.session_state[key] = value


# ---------------------------------------------------------------- inputs
with st.sidebar:
    st.markdown('<div class="side-title">Project inputs</div>'
                '<div class="side-sub">Base case: IRENA 2024 global averages and stated assumptions.</div>',
                unsafe_allow_html=True)

    raw_currency = st.text_input("Currency", key="currency", max_chars=3,
                                 help="Three-letter code. Nothing is converted: costs are read in this currency.")
    currency = raw_currency.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        st.error("Use a three-letter code, e.g. USD, EUR, MAD.")
        currency = BASE_CURRENCY
    elif currency != BASE_CURRENCY:
        st.warning(f"The base-case costs are in USD and are not converted. Enter CAPEX and OPEX in {currency}.")

    st.markdown('<div class="side-h">Costs</div>', unsafe_allow_html=True)
    capex = st.number_input(f"CAPEX ({currency}/kW)", key="capex", min_value=0.0, step=10.0, format="%.0f",
                            help="Total installed cost per kW, paid at the start (year 0).")
    opex = st.number_input(f"OPEX ({currency}/kW/yr)", key="opex", min_value=0.0, step=1.0, format="%.0f",
                           help="Fixed operation and maintenance cost per kW and per year.")

    st.markdown('<div class="side-h">Resource and finance</div>', unsafe_allow_html=True)
    cf = st.slider("Capacity factor (%)", 10.0, 60.0, key="cf", step=0.5, format="%.1f%%",
                   help="Average output as a share of full-power output over a year.")
    rate = st.slider("Real discount rate (%)", 0.0, 15.0, key="rate", step=0.1, format="%.1f%%",
                     help="Cost of capital in real terms (WACC).")
    lifetime = st.slider("Lifetime (years)", 10, 40, key="lifetime", step=1)
    capacity = st.number_input("Capacity (MW)", key="capacity", min_value=0.1, step=5.0, format="%.1f",
                               help="Sets energy and total costs. It does not change the LCOE.")

    st.button("Reset to base case", on_click=reset, width="stretch")

try:
    project = WindProject(capacity_mw=capacity, capex_per_kw=capex, opex_per_kw_year=opex,
                          capacity_factor=cf / 100, lifetime_years=int(lifetime), discount_rate=rate / 100)
except ValueError as error:
    st.error(f"Invalid input: {error}")
    st.stop()

is_usd = currency == BASE_CURRENCY
parts = lcoe_components(project)
value = parts["total"]
base_value = lcoe(BASE_CASE)
energy = annual_energy_mwh(project)
capex_share = parts["capex"] / value if value else 0


def money(amount: float) -> str:
    """Large amounts in millions or billions, with the currency code."""
    for size, suffix in ((1e9, "bn"), (1e6, "M"), (1e3, "k")):
        if abs(amount) >= size:
            return f"{amount / size:,.1f} {suffix}"
    return f"{amount:,.0f}"


# ---------------------------------------------------------------- header and key figures
st.markdown(
    '<div class="eyebrow">Onshore wind · Project economics</div>'
    '<div class="title">Levelised cost of energy</div>'
    '<div class="lede">The constant price per MWh at which a wind project recovers all its costs and pays its '
    "cost of capital over its life. Change the inputs in the side panel: every figure and chart updates.</div>",
    unsafe_allow_html=True,
)

if is_usd and abs(value - base_value) > 0.05:
    delta = f"{value - base_value:+.1f} vs base case ({base_value:.1f})"
else:
    delta = f"{value / 10:,.2f} {'US cents' if is_usd else currency + ' cents'} per kWh"

st.markdown(
    f"""
<div class="kpis">
  <div class="kpi main">
    <span class="label">LCOE</span>
    <span class="value">{value:,.1f}<span class="unit">{currency}/MWh</span></span>
    <span class="sub">{delta}</span>
  </div>
  <div class="kpi">
    <span class="label">Cost split</span>
    <div class="split"><div class="capex" style="width:{capex_share:.1%}"></div>
      <div class="opex" style="width:{1 - capex_share:.1%}"></div></div>
    <span class="sub"><span class="legend-dot" style="background:#257de0"></span>CAPEX {parts['capex']:,.1f}
      ({capex_share:.0%})<br><span class="legend-dot" style="background:#9dc8f7"></span>OPEX {parts['opex']:,.1f}
      ({1 - capex_share:.0%})</span>
  </div>
  <div class="kpi">
    <span class="label">Annual energy</span>
    <span class="value">{energy:,.0f}<span class="unit">MWh</span></span>
    <span class="sub">{capacity:,.1f} MW × {cf:.1f}% × 8,760 h</span>
  </div>
  <div class="kpi">
    <span class="label">Total CAPEX</span>
    <span class="value">{money(total_capex(project))}<span class="unit">{currency}</span></span>
    <span class="sub">OPEX {money(annual_opex(project))} {currency} per year</span>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

if is_usd:
    st.markdown(
        f'<div class="ref">Reference: <b>{IRENA_2024_ONSHORE_LCOE_USD_PER_MWH} USD/MWh</b>, the global weighted '
        "average for onshore wind commissioned in 2024 "
        f'(<a href="{IRENA_URL}" target="_blank">IRENA, 2025</a>). It is not an input of this model; '
        "the Method tab explains the gap.</div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown(f'<div class="ref">Costs in {currency} as entered. No comparison with IRENA figures, which are '
                "in USD.</div>", unsafe_allow_html=True)


if value <= 0:
    st.info("With CAPEX and OPEX both at zero the LCOE is zero, so there is nothing to compare. "
            "Enter a cost above zero to see the sensitivity charts.")
    st.stop()


def data_expander(df: pd.DataFrame, name: str) -> None:
    with st.expander("Data"):
        st.dataframe(df, width="stretch", hide_index=True)
        st.download_button("Download CSV", df.to_csv(index=False).encode(), f"{name}.csv", "text/csv")


tab_tornado, tab_spider, tab_grid, tab_method = st.tabs(
    ["Sensitivity", "Input sweep", "CAPEX × capacity factor", "Method and sources"])

# ---------------------------------------------------------------- tornado
with tab_tornado:
    swing_pct = st.segmented_control("Change applied to each input", [10, 20, 30], default=20,
                                     format_func=lambda v: f"±{v}%", key="swing") or 20
    swing = swing_pct / 100
    table = tornado_table(project, swing)
    top = table.iloc[0]
    st.markdown(
        f'<div class="takeaway">With ±{swing_pct}% on each input, one at a time, <b>{top["input"].lower()}</b> '
        f'moves the LCOE the most: from {min(top["lcoe_at_low"], top["lcoe_at_high"]):,.1f} to '
        f'{max(top["lcoe_at_low"], top["lcoe_at_high"]):,.1f} {currency}/MWh.</div>',
        unsafe_allow_html=True,
    )
    st.altair_chart(web_charts.tornado(table, project, swing, currency), width="stretch")
    st.markdown('<div class="note">Each bar moves one input while the others stay at the values in the side panel. '
                "Interactions between inputs are not shown here; see the CAPEX × capacity factor tab.</div>",
                unsafe_allow_html=True)
    shown = table[["input", "low_value", "high_value", "lcoe_at_low", "lcoe_at_high", "range"]].round(3)
    data_expander(shown, "tornado")

# ---------------------------------------------------------------- spider
with tab_spider:
    spider = spider_table(project)
    cf_rows = spider[spider["field"] == "capacity_factor"].set_index("input_change")["lcoe_change"]
    up, down = cf_rows.get(-0.2, float("nan")), cf_rows.get(0.2, float("nan"))
    st.markdown(
        f'<div class="takeaway">The capacity factor acts asymmetrically because energy is in the denominator: '
        f"<b>20% less wind output raises the LCOE by {up:.0%}</b>, while 20% more lowers it by only "
        f"{-down:.0%}.</div>",
        unsafe_allow_html=True,
    )
    st.altair_chart(web_charts.spider(spider, project, currency), width="stretch")
    st.markdown('<div class="note">Lifetime is left out: its effect flattens beyond about 25 years. '
                "Hover the chart to read every line at one change.</div>", unsafe_allow_html=True)
    data_expander(spider.drop(columns=["field"]).round(4), "spider")

# ---------------------------------------------------------------- heatmap
with tab_grid:
    capex_values, cf_values = grid_axes(project)
    grid = grid_table(project, capex_values, cf_values)
    st.markdown(
        '<div class="takeaway">The two inputs that matter most, moved together. '
        "A costlier project on a windier site can beat a cheaper one on an average site.</div>",
        unsafe_allow_html=True,
    )
    st.altair_chart(web_charts.heatmap(grid, project, currency), width="stretch")
    note = f"LCOE in {currency}/MWh. The outlined cell is the current case."
    if is_usd:
        p5, p95 = IRENA_2024_CAPEX_P5_P95_USD_PER_KW
        note += (f" For scale, IRENA reports 5th to 95th percentile installed costs of {p5:,} to {p95:,} USD/kW "
                 "for onshore wind in 2024.")
    st.markdown(f'<div class="note">{note}</div>', unsafe_allow_html=True)
    flat = grid.reset_index().melt(id_vars="capacity_factor", var_name="capex_per_kw", value_name="lcoe").round(3)
    data_expander(flat, "grid_capex_cf")

# ---------------------------------------------------------------- method
def h(text: str) -> None:
    st.markdown(f'<div class="h">{text}</div>', unsafe_allow_html=True)


def bullets(items: list[str]) -> None:
    st.markdown('<ul class="list">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>", unsafe_allow_html=True)


with tab_method:
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        h("Formula")
        st.latex(r"\mathrm{LCOE}=\frac{\mathrm{CAPEX}+\displaystyle\sum_{t=1}^{N}\frac{\mathrm{OPEX}}{(1+r)^t}}"
                 r"{\displaystyle\sum_{t=1}^{N}\frac{E}{(1+r)^t}}")
        st.latex(r"E = P \times CF \times 8760\ \mathrm{h}")
        st.markdown(
            '<div class="body">Costs and energy are both discounted, so the LCOE is the constant price per MWh '
            "that makes the project's net present value zero at the discount rate <i>r</i>.</div>",
            unsafe_allow_html=True)
        bullets([
            "CAPEX is paid at year 0; OPEX and energy come at the end of each year 1 to <i>N</i>.",
            "All values are in real terms (no inflation), with no degradation, taxes or subsidies.",
            "The test suite checks the result against the annuity form: "
            "LCOE = (CAPEX × CRF + OPEX) / E.",
        ])
        h(f"Why the base case gives {base_value:.1f} and not IRENA's {IRENA_2024_ONSHORE_LCOE_USD_PER_MWH}")
        st.markdown(
            '<div class="body">IRENA&rsquo;s value is a global average weighted by installed capacity, and China made '
            "up most of the 2024 additions, at lower costs. The OPEX and discount rate used here are assumptions, "
            "not IRENA's. The gap is a difference of inputs, not of method.</div>", unsafe_allow_html=True)
        h("Limits")
        bullets([
            "Not a selling price or a profitability study.",
            "No curtailment, no grid costs beyond CAPEX, no value of the energy at different hours.",
            "One-at-a-time sensitivity only: no probabilistic risk analysis.",
        ])
    with right:
        h("Base-case inputs")
        sources = {
            "capex_per_kw": "IRENA 2024, global weighted average",
            "opex_per_kw_year": "Assumption, within IRENA's 20–93 range",
            "capacity_factor": "IRENA 2024, global weighted average",
            "lifetime_years": "Assumption",
            "discount_rate": "Assumption, real WACC",
        }
        rows = [(LABELS[f], format_value(f, getattr(BASE_CASE, f)), src) for f, src in sources.items()]
        rows.append(("Capacity", f"{BASE_CASE.capacity_mw:g} MW", "Assumption, does not change the LCOE"))
        body = "".join(f"<tr><td>{a}</td><td class='num'>{b}</td><td class='src'>{c}</td></tr>" for a, b, c in rows)
        st.markdown(f'<table class="inputs"><thead><tr><th>Input</th><th class="num">Value</th><th>Source</th>'
                    f"</tr></thead><tbody>{body}</tbody></table>", unsafe_allow_html=True)
        h("References")
        st.markdown(
            f'<div class="body">IRENA (2025), <a href="{IRENA_URL}" target="_blank">Renewable Power Generation '
            "Costs in 2024</a>, International Renewable Energy Agency, Abu Dhabi.<br><br>"
            f'Source code, tests and the command-line version: <a href="{REPO_URL}" target="_blank">'
            "github.com/ebenkambou/wind-lcoe</a>.</div>", unsafe_allow_html=True)

st.markdown(
    f'<div class="foot">Learning project. Every input is sourced or marked as an assumption. '
    f'<a href="{REPO_URL}" target="_blank">Source on GitHub</a> · MIT licence · '
    f'Data: <a href="{IRENA_URL}" target="_blank">IRENA (2025)</a></div>',
    unsafe_allow_html=True,
)
