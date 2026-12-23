"""Web app for the wind LCOE calculator: streamlit run streamlit_app.py

English or French: switch in the side panel, or open the page with ?lang=fr.
"""

from __future__ import annotations

import re
from base64 import b64encode
from pathlib import Path

import pandas as pd
import streamlit as st

from lcoe import web_charts
from lcoe.defaults import (
    BASE_CASE,
    BASE_CURRENCY,
    IRENA_2024_CAPEX_P5_P95_USD_PER_KW,
    IRENA_2024_ONSHORE_LCOE_USD_PER_MWH,
)
from lcoe.currency import RATES_2024, convert, per_usd
from lcoe.i18n import LANGUAGES, NNBSP, TEXT, in_sentence, label, num, pct, value_text
from lcoe.model import WindProject, annual_energy_mwh, annual_opex, lcoe, lcoe_components, total_capex
from lcoe.sensitivity import grid_axes, grid_table, spider_table, tornado_table

REPO_URL = "https://github.com/ebenkambou/wind-lcoe"
IRENA_URL = "https://www.irena.org/Publications/2025/Jun/Renewable-Power-Generation-Costs-in-2024"
ASSETS = Path(__file__).parent / "assets"
LOGO = "data:image/svg+xml;base64," + b64encode((ASSETS / "logo.svg").read_bytes()).decode()

if "lang" not in st.session_state:
    requested = st.query_params.get("lang", "en")
    st.session_state["lang"] = requested if requested in LANGUAGES else "en"
lang = st.session_state["lang"]
T = TEXT[lang]

st.set_page_config(page_title=T["page_title"], page_icon=str(ASSETS / "icon.png"), layout="wide",
                   initial_sidebar_state="auto")

CSS = """
<style>
#MainMenu, [data-testid="stDecoration"], footer {display: none !important;}
/* Opaque header: the sidebar button and the hosting toolbar never sit on top of the content. */
[data-testid="stHeader"] {background: rgba(255,255,255,.96); backdrop-filter: blur(6px);}
/* Charts keep a readable width on phones and scroll sideways instead of squeezing. */
[class*="st-key-chart-"] {overflow-x: auto; overflow-y: hidden; -webkit-overflow-scrolling: touch;}
.st-key-chart-spider .vega-embed, .st-key-chart-grid .vega-embed {min-width: 620px;}
.swipe {display: none; font-size: .8rem; color: #666; margin: -.2rem 0 .4rem 0;}
@media (max-width: 680px) {.swipe {display: block;}}
.block-container {max-width: 1180px; padding-top: 4.4rem; padding-bottom: 3rem;}
html, body, [class*="css"] {font-feature-settings: "tnum" 1;}
h1, h2, h3 {letter-spacing: -0.015em;}

.brand {display: flex; align-items: center; gap: 16px; margin: 0 0 .7rem 0;}
.brand img {width: 60px; height: 60px; flex: none;}
.brand .title {margin: 0;}
@media (max-width: 560px) {.brand {gap: 12px;} .brand img {width: 48px; height: 48px;} .brand .title {font-size: 1.6rem;}}
.eyebrow {font-size: .78rem; letter-spacing: .09em; text-transform: uppercase; color: #666; font-weight: 600;
          margin: 0 0 .35rem 0;}
.title {font-size: 2.15rem; font-weight: 650; color: #191919; letter-spacing: -0.025em; line-height: 1.15;
        margin: 0 0 .5rem 0;}
.lede {font-size: 1.02rem; color: #555; max-width: 720px; line-height: 1.55; margin: 0 0 1.8rem 0;}

.kpis {display: grid; grid-template-columns: 1.35fr 1fr 1fr 1fr; gap: 14px; margin-bottom: .9rem;}
/* Columns follow the room left by the side panel, not the window width. */
[data-testid="stMarkdownContainer"]:has(> .kpis) {container-type: inline-size;}
@container (max-width: 800px) {.kpis {grid-template-columns: 1fr 1fr;}}
@container (max-width: 480px) {.kpis {grid-template-columns: 1fr;}}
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
    "cost_currency": BASE_CURRENCY,  # currency the CAPEX and OPEX values are in
    "costs_edited": False,  # True once the user types costs by hand
    "capacity": float(BASE_CASE.capacity_mw),
    "capex": float(BASE_CASE.capex_per_kw),
    "opex": float(BASE_CASE.opex_per_kw_year),
    "cf": round(BASE_CASE.capacity_factor * 100, 1),
    "lifetime": int(BASE_CASE.lifetime_years),
    "rate": round(BASE_CASE.discount_rate * 100, 1),
}
for key, default in DEFAULTS.items():
    st.session_state.setdefault(key, default)

CF_OPTIONS = [round(10 + 0.5 * i, 1) for i in range(101)]  # 10 to 60 %
RATE_OPTIONS = [round(0.1 * i, 1) for i in range(151)]  # 0 to 15 %
LIFETIME_OPTIONS = list(range(10, 41))


def reset() -> None:
    for key, default in DEFAULTS.items():
        st.session_state[key] = default


def set_language() -> None:
    st.query_params["lang"] = st.session_state["lang"]


def synced_slider(key: str, label_text: str, options: list, **kwargs):
    """Select slider whose display depends on the language.

    Its widget key carries the language, so the slider is rebuilt with the right
    labels after a switch; the value itself lives in st.session_state[key].
    """
    widget_key = f"{key}_{lang}"
    if st.session_state.get(widget_key) != st.session_state[key]:
        st.session_state[widget_key] = st.session_state[key]

    def sync() -> None:
        st.session_state[key] = st.session_state[widget_key]

    st.select_slider(label_text, options, key=widget_key, on_change=sync, **kwargs)
    return st.session_state[key]


def _code(text: str) -> str | None:
    code = text.strip().upper()
    return code if re.fullmatch(r"[A-Z]{3}", code) else None


def on_currency_change() -> None:
    """Convert the costs to the new currency when a 2024 rate is available."""
    new, old = _code(st.session_state["currency"]), st.session_state["cost_currency"]
    if new is None or new == old:
        return
    factor = convert(1.0, old, new)
    if factor is not None:
        st.session_state["capex"] *= factor
        st.session_state["opex"] *= factor
        st.session_state["cost_currency"] = new


def on_cost_change() -> None:
    """Costs typed by hand are in the currency shown."""
    st.session_state["costs_edited"] = True
    code = _code(st.session_state["currency"])
    if code:
        st.session_state["cost_currency"] = code


def html(text: str) -> None:
    st.markdown(text, unsafe_allow_html=True)


# ---------------------------------------------------------------- inputs
with st.sidebar:
    st.segmented_control(T["language"], list(LANGUAGES), format_func=LANGUAGES.get, key="lang",
                         on_change=set_language, label_visibility="collapsed", required=True)
    html(f'<div class="side-title">{T["side_title"]}</div><div class="side-sub">{T["side_sub"]}</div>')

    raw_currency = st.text_input(T["currency"], key="currency", help=T["currency_help"],
                                 on_change=on_currency_change)
    currency = _code(raw_currency)
    if currency is None:
        st.error(T["currency_bad"])
        currency = st.session_state["cost_currency"]
    elif currency != st.session_state["cost_currency"]:
        st.warning(T["no_rate"].format(cur=currency, from_cur=st.session_state["cost_currency"]))
    elif currency in RATES_2024 and not st.session_state["costs_edited"]:
        rate = RATES_2024[currency]
        st.caption(T["converted"].format(rate=num(rate.per_usd, 4, lang), cur=currency, src=rate.source))

    html(f'<div class="side-h">{T["costs"]}</div>')
    capex = st.number_input(T["capex"].format(cur=currency), key="capex", min_value=0.0, step=10.0,
                            format="%.0f", help=T["capex_help"], on_change=on_cost_change)
    opex = st.number_input(T["opex"].format(cur=currency), key="opex", min_value=0.0, step=1.0,
                           format="%.0f", help=T["opex_help"], on_change=on_cost_change)

    html(f'<div class="side-h">{T["resource"]}</div>')
    cf = synced_slider("cf", T["cf"], CF_OPTIONS, help=T["cf_help"],
                       format_func=lambda v: pct(v / 100, 1, lang))
    rate = synced_slider("rate", T["rate"], RATE_OPTIONS, help=T["rate_help"],
                         format_func=lambda v: pct(v / 100, 1, lang))
    lifetime = synced_slider("lifetime", T["lifetime"], LIFETIME_OPTIONS,
                             format_func=lambda v: T["years"].format(n=v))
    capacity = st.number_input(T["capacity"], key="capacity", min_value=0.1, step=5.0, format="%.1f",
                               help=T["capacity_help"])

    st.button(T["reset"], on_click=reset, width="stretch")

try:
    project = WindProject(capacity_mw=capacity, capex_per_kw=capex, opex_per_kw_year=opex,
                          capacity_factor=cf / 100, lifetime_years=int(lifetime), discount_rate=rate / 100)
except ValueError as error:
    st.error(T["invalid"].format(err=error))
    st.stop()

fx = per_usd(currency)  # units of the shown currency per USD (2024 average), or None
parts = lcoe_components(project)
value = parts["total"]
base_value = lcoe(BASE_CASE)
energy = annual_energy_mwh(project)
capex_share = parts["capex"] / value if value else 0


def money(amount: float) -> str:
    """Large amounts in thousands, millions or billions."""
    for size, key in ((1e9, "billion"), (1e6, "million"), (1e3, "thousand")):
        if abs(amount) >= size:
            return f"{num(amount / size, 1, lang)} {T[key]}"
    return num(amount, 0, lang)


# ---------------------------------------------------------------- header and key figures
html(f'<div class="brand"><img src="{LOGO}" alt=""><div><div class="eyebrow">{T["eyebrow"]}</div>'
     f'<div class="title">{T["title"]}</div></div></div>'
     f'<div class="lede">{T["lede"]}</div>')

if fx is not None and abs(value - base_value * fx) > 0.05:
    delta = T["delta"].format(d=num(value - base_value * fx, 1, lang, sign=True), b=num(base_value * fx, 1, lang))
else:
    delta = T["per_kwh"].format(v=num(value / 1000, 4, lang), cur=currency)

hours = num(8760, 0, lang)
html(f"""
<div class="kpis">
  <div class="kpi main">
    <span class="label">LCOE</span>
    <span class="value">{num(value, 1, lang)}<span class="unit">{currency}/MWh</span></span>
    <span class="sub">{delta}</span>
  </div>
  <div class="kpi">
    <span class="label">{T["split"]}</span>
    <div class="split"><div class="capex" style="width:{capex_share:.1%}"></div>
      <div class="opex" style="width:{1 - capex_share:.1%}"></div></div>
    <span class="sub"><span class="legend-dot" style="background:#257de0"></span>CAPEX {num(parts['capex'], 1, lang)}
      ({pct(capex_share, 0, lang)})<br><span class="legend-dot" style="background:#9dc8f7"></span>OPEX
      {num(parts['opex'], 1, lang)} ({pct(1 - capex_share, 0, lang)})</span>
  </div>
  <div class="kpi">
    <span class="label">{T["energy"]}</span>
    <span class="value">{num(energy, 0, lang)}<span class="unit">MWh</span></span>
    <span class="sub">{num(capacity, 1, lang)} MW × {pct(cf / 100, 1, lang)} × {hours}{NNBSP}h</span>
  </div>
  <div class="kpi">
    <span class="label">{T["total_capex"]}</span>
    <span class="value">{money(total_capex(project))}<span class="unit">{currency}</span></span>
    <span class="sub">{T["opex_year"].format(v=money(annual_opex(project)), cur=currency)}</span>
  </div>
</div>
""")

if fx is not None:
    ref = T["ref"].format(irena=IRENA_2024_ONSHORE_LCOE_USD_PER_MWH, url=IRENA_URL)
    if currency != BASE_CURRENCY:
        ref += T["ref_conv"].format(v=num(IRENA_2024_ONSHORE_LCOE_USD_PER_MWH * fx, 0, lang), cur=currency)
    html(f'<div class="ref">{ref}</div>')
else:
    html(f'<div class="ref">{T["ref_other"].format(cur=currency)}</div>')

if value <= 0:
    st.info(T["zero"])
    st.stop()


def data_expander(df: pd.DataFrame, name: str) -> None:
    with st.expander(T["data"]):
        st.dataframe(df, width="stretch", hide_index=True)
        st.download_button(T["download"], df.to_csv(index=False).encode("utf-8-sig"), f"{name}.csv", "text/csv")


tab_tornado, tab_spider, tab_grid, tab_method = st.tabs(T["tabs"])

# ---------------------------------------------------------------- tornado
with tab_tornado:
    swing_pct = st.segmented_control(T["swing"], [10, 20, 30], default=20, key="swing",
                                     format_func=lambda v: f"±{pct(v / 100, 0, lang)}") or 20
    swing = swing_pct / 100
    table = tornado_table(project, swing)
    top = table.iloc[0]
    s = pct(swing, 0, lang)
    html('<div class="takeaway">' + T["tornado_take"].format(
        s=s, name=in_sentence(top["field"], lang), cur=currency,
        lo=num(min(top["lcoe_at_low"], top["lcoe_at_high"]), 1, lang),
        hi=num(max(top["lcoe_at_low"], top["lcoe_at_high"]), 1, lang)) + "</div>")
    with st.container(key="chart-tornado"):
        st.altair_chart(web_charts.tornado(table, project, swing, currency, lang), width="stretch")
    html(f'<div class="note">{T["tornado_note"]}</div>')
    shown = pd.DataFrame({
        T["tt_input"]: [label(f, lang) for f in table["field"]],
        T["t_low_value"].format(s=s): [value_text(f, v, currency, lang) for f, v in zip(table["field"], table["low_value"])],
        T["t_high_value"].format(s=s): [value_text(f, v, currency, lang) for f, v in zip(table["field"], table["high_value"])],
        T["t_lcoe_low"].format(s=s): table["lcoe_at_low"].round(2),
        T["t_lcoe_high"].format(s=s): table["lcoe_at_high"].round(2),
        T["t_range"]: table["range"].round(2),
    })
    data_expander(shown, "tornado")

# ---------------------------------------------------------------- spider
with tab_spider:
    spider = spider_table(project)
    cf_rows = spider[spider["field"] == "capacity_factor"].set_index("input_change")["lcoe_change"]
    html('<div class="takeaway">' + T["spider_take"].format(
        up=pct(cf_rows.get(-0.2, float("nan")), 0, lang), down=pct(-cf_rows.get(0.2, float("nan")), 0, lang))
        + "</div>")
    html(f'<div class="swipe">{T["swipe"]}</div>')
    with st.container(key="chart-spider"):
        st.altair_chart(web_charts.spider(spider, project, currency, lang), width="stretch")
    html(f'<div class="note">{T["spider_note"]}</div>')
    shown = pd.DataFrame({
        T["tt_input"]: [label(f, lang) for f in spider["field"]],
        T["t_change"]: spider["input_change"].round(2),
        T["t_input_value"]: [value_text(f, v, currency, lang) for f, v in zip(spider["field"], spider["input_value"])],
        f"LCOE ({currency}/MWh)": spider["lcoe"].round(2),
        T["t_lcoe_change"]: spider["lcoe_change"].round(4),
    })
    data_expander(shown, "spider")

# ---------------------------------------------------------------- heatmap
with tab_grid:
    capex_values, cf_values = grid_axes(project)
    grid = grid_table(project, capex_values, cf_values)
    html(f'<div class="takeaway">{T["grid_take"]}</div>')
    html(f'<div class="swipe">{T["swipe"]}</div>')
    with st.container(key="chart-grid"):
        st.altair_chart(web_charts.heatmap(grid, project, currency, lang), width="stretch")
    note = T["grid_note"].format(cur=currency)
    if fx is not None:
        p5, p95 = IRENA_2024_CAPEX_P5_P95_USD_PER_KW
        note += T["grid_irena"].format(p5=num(p5 * fx, 0, lang), p95=num(p95 * fx, 0, lang), cur=currency,
                                       conv="" if currency == BASE_CURRENCY else T["converted_short"])
    html(f'<div class="note">{note}</div>')
    flat = grid.reset_index().melt(id_vars="capacity_factor", var_name="capex_per_kw", value_name="lcoe").round(3)
    flat.columns = [label("capacity_factor", lang), f"CAPEX ({currency}/kW)", f"LCOE ({currency}/MWh)"]
    data_expander(flat, "grid_capex_cf")


# ---------------------------------------------------------------- method
def h(text: str) -> None:
    html(f'<div class="h">{text}</div>')


def bullets(items: list[str]) -> None:
    html('<ul class="list">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>")


with tab_method:
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        h(T["formula"])
        st.latex(r"\mathrm{LCOE}=\frac{\mathrm{CAPEX}+\displaystyle\sum_{t=1}^{N}\frac{\mathrm{OPEX}}{(1+r)^t}}"
                 r"{\displaystyle\sum_{t=1}^{N}\frac{E}{(1+r)^t}}")
        st.latex(r"E = P \times CF \times 8760\ \mathrm{h}")
        html(f'<div class="body">{T["formula_text"]}</div>')
        bullets(T["formula_points"])
        h(T["why"].format(b=num(base_value, 1, lang), irena=IRENA_2024_ONSHORE_LCOE_USD_PER_MWH))
        html(f'<div class="body">{T["why_text"]}</div>')
        h(T["limits"])
        bullets(T["limits_points"])
    with right:
        h(T["inputs"])
        sources = {
            "capex_per_kw": T["src_irena"],
            "opex_per_kw_year": T["src_opex"],
            "capacity_factor": T["src_irena"],
            "lifetime_years": T["src_assumption"],
            "discount_rate": T["src_rate"],
        }
        rows = [(label(f, lang), value_text(f, getattr(BASE_CASE, f), BASE_CURRENCY, lang), src)
                for f, src in sources.items()]
        rows.append((T["capacity_label"], f"{num(BASE_CASE.capacity_mw, 0, lang)} MW", T["src_capacity"]))
        body = "".join(f"<tr><td>{a}</td><td class='num'>{b}</td><td class='src'>{c}</td></tr>" for a, b, c in rows)
        html(f'<table class="inputs"><thead><tr><th>{T["col_input"]}</th><th class="num">{T["col_value"]}</th>'
             f'<th>{T["col_source"]}</th></tr></thead><tbody>{body}</tbody></table>')
        h(T["references"])
        html(f'<div class="body">{T["ref_irena"].format(url=IRENA_URL)}<br><br>{T["ref_code"].format(url=REPO_URL)}'
             "</div>")

html(f'<div class="foot">{T["foot"].format(repo=REPO_URL, irena=IRENA_URL)}</div>')
