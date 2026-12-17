# Wind LCOE calculator with sensitivity analysis

A small Python tool that computes the discounted levelised cost of energy (LCOE)
of a wind project and shows how it responds to CAPEX, OPEX, capacity factor,
discount rate and lifetime. It runs from the command line or as an interactive
web app, in English or French.

**Try it online: [wind-lcoe.streamlit.app](https://wind-lcoe.streamlit.app/)**
(French: [wind-lcoe.streamlit.app/?lang=fr](https://wind-lcoe.streamlit.app/?lang=fr)).
The free hosting puts the app to sleep when nobody uses it; the first visit
after a pause can take about half a minute to wake it.

It is a learning project: the model is deliberately simple, every input is either
sourced or marked as an assumption, and the limits are listed below.

![Tornado chart of wind LCOE sensitivity](outputs/tornado.png)

## Result for the base case

| | |
|---|---|
| LCOE | **43.4 USD/MWh** |
| of which CAPEX | 30.0 USD/MWh (69%) |
| of which OPEX | 13.4 USD/MWh (31%) |
| Annual energy (50 MW) | 148,920 MWh |

With ±20% on each input, taken one at a time, the capacity factor moves the
LCOE the most (36.2 to 54.3 USD/MWh), followed by CAPEX (37.4 to 49.4), the
discount rate (39.7 to 47.3), OPEX (40.7 to 46.1) and lifetime (41.6 to 46.4).

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python -m lcoe                 # base case, writes charts and CSV files to outputs/
python -m pytest -q            # 44 tests
```

Change any input from the command line:

```bash
python -m lcoe --capex 1300 --cf 38% --rate 8% --lifetime 30
python -m lcoe --swing 10%     # tornado at ±10% instead of ±20%
python -m lcoe --no-charts     # print the result only
python -m lcoe --help
```

Rates accept `0.07`, `7` or `7%`.

### Web app

```bash
streamlit run streamlit_app.py   # opens http://localhost:8501
```

The app uses the same model and sensitivity code as the command line. Inputs sit
in a side panel; the LCOE, its CAPEX/OPEX split and the three sensitivity charts
update as you change them. Charts are interactive (hover for values), and each
one has its data table and a CSV download. A Method tab gives the formula, the
sources and the limits.

The app is in English and French: switch in the side panel, or open it with
`?lang=fr` at the end of the address. French uses the decimal comma and French
number spacing (43,4 USD/MWh; 1 041 USD/kW).

In the web app, USD, EUR and MAD are converted automatically. The base case
is in 2024 US dollars, so it is converted at the 2024 annual average rate, not
at today's rate: 1 EUR = 1.0824 USD (ECB reference rate) and 1 USD = 9.9424 MAD
(IMF Exchange Rates dataset). The result is the same average project expressed
in another currency, not a local cost estimate. Any other code keeps the costs
as they are and asks for your own CAPEX and OPEX.

### Other currencies (command line)

The formula does not depend on the currency: the LCOE comes out in the
currency of CAPEX and OPEX. `--currency` sets that currency for every label:

```bash
python -m lcoe --currency MAD --capex 10000 --opex 400   # illustrative values, not market data
```

No conversion is applied. The base case values are in USD, so with any other
currency `--capex` and `--opex` are required, and the IRENA references are
left out of the report and charts. Charts go to `outputs/<currency>/`.
Use costs from the same price year as the discount rate (real terms).

## Method

The LCOE is the constant price per MWh at which the discounted revenue over the
project life equals the discounted costs:

$$
\text{LCOE} = \frac{\text{CAPEX} + \sum_{t=1}^{N} \dfrac{\text{OPEX}}{(1+r)^t}}{\sum_{t=1}^{N} \dfrac{E}{(1+r)^t}},
\qquad E = P \times CF \times 8760\ \text{h}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| CAPEX | total installed cost, paid at year 0 | USD |
| OPEX | fixed operation and maintenance cost, every year | USD/year |
| E | net annual energy | MWh/year |
| P | installed capacity | MW |
| CF | net capacity factor | – |
| r | real discount rate (cost of capital) | – |
| N | economic lifetime | years |

Conventions: real terms (constant USD, real discount rate), CAPEX at t = 0,
OPEX and energy at the end of each year from t = 1 to N, no degradation.

The energy in the denominator is discounted too. This is not an accounting
trick: it is what makes the LCOE equal to a constant price that recovers all
costs, including the return on capital.

Because OPEX and energy are constant, the same result can be written with the
capital recovery factor (CRF):

$$
\text{LCOE} = \frac{\text{CAPEX} \times \text{CRF} + \text{OPEX}}{E},
\qquad \text{CRF} = \frac{r(1+r)^N}{(1+r)^N - 1}
$$

The code computes the LCOE year by year (`lcoe/model.py`), and the tests check
that it matches the CRF formula and a hand calculation.

## Inputs

| Input | Base case | Status |
|---|---|---|
| CAPEX (total installed cost) | 1,041 USD/kW | IRENA (2025): global weighted average for onshore wind projects commissioned in 2024 |
| Capacity factor | 34% | IRENA (2025): global weighted average for new onshore wind projects in 2024 |
| OPEX | 40 USD/kW/year | Assumption. IRENA (2025) reports onshore wind O&M costs between about 20 (Brazil) and 93 USD/kW/year (Japan) in 2024 |
| Lifetime | 25 years | Assumption |
| Real discount rate | 7% | Assumption, for illustration only |
| Capacity | 50 MW | Assumption. It does not change the LCOE in this model, as all costs scale with capacity |

### Why 43.4 and not IRENA's 34 USD/MWh?

IRENA reports a global weighted average LCOE of 0.034 USD/kWh (34 USD/MWh) for
onshore wind in 2024. That figure is built from project-level data, with
country-specific costs and financing, and the global average is weighted heavily
toward China (71% of 2024 additions). This example uses a single 7% real
discount rate and 40 USD/kW/year O&M, both assumptions. The gap shows how much
the result depends on those two inputs. It does not mean either number is wrong.

## Sensitivity analysis

**Tornado** (above): each input moved alone by ±20%. Bars are sorted by the
LCOE range they produce.

**Spider**: each input moved alone from −30% to +30%. CAPEX, OPEX and the
discount rate give near-straight lines. The capacity factor curve bends because
the LCOE varies with 1/CF: losing 20% of the capacity factor raises the LCOE by
25%, while gaining 20% lowers it by only 17%.

![Spider chart](outputs/spider.png)

**CAPEX × capacity factor grid**: the two largest drivers changed together, with
the IRENA 2024 5th–95th percentile range of installed cost shown for context.

![Heatmap of LCOE across CAPEX and capacity factor](outputs/heatmap_capex_cf.png)

The data behind each chart is written to `outputs/*.csv`.

## Limits

- One-at-a-time sensitivity: it ignores interactions between inputs, except for
  the CAPEX × capacity factor grid. It is not a probabilistic (Monte Carlo) analysis.
- Constant annual energy and OPEX: no turbine degradation, no availability
  profile, no O&M cost escalation, no major component replacement.
- No taxes, depreciation, subsidies, debt structure, decommissioning cost or
  residual value. The discount rate stands in for the whole cost of capital.
- The capacity factor is taken as a net value: wake, electrical and
  availability losses are not modelled separately.
- LCOE compares generation costs only. It says nothing about the value of the
  energy (time of production, curtailment, grid connection costs, balancing).
- The base case mixes global averages and assumptions. It does not describe a
  real project or a specific country.

## Project structure

```
lcoe/
  model.py        LCOE, energy, CRF; input validation
  defaults.py     base case with sources and assumptions
  sensitivity.py  tornado, spider and grid tables (pandas)
  palette.py      chart colours shared by the PNG and web charts
  i18n.py         English and French text and number formats for the web app
  currency.py     2024 average exchange rates (ECB, IMF) and conversion
  plots.py        static charts (matplotlib)
  web_charts.py   interactive charts for the web app (Altair)
  cli.py          command-line interface, currency option
streamlit_app.py  web app
.streamlit/       web app theme
tests/
  test_model.py   hand calculation, CRF check, directions, invalid inputs
  test_cli.py     default run, currency rules, report
  test_app.py     headless runs of the web app, edge cases, language switch
  test_i18n.py    translations complete, number formats
  test_currency.py  rates match their sources, conversions
outputs/          charts (PNG) and data (CSV) from the base case
```

## References

- IRENA (2025), *Renewable Power Generation Costs in 2024*, International
  Renewable Energy Agency, Abu Dhabi.
  <https://www.irena.org/Publications/2025/Jun/Renewable-Power-Generation-Costs-in-2024>
- The discounted LCOE and the capital recovery factor are standard formulas in
  energy economics.

## Context

This is the first of a series of small engineering projects in energy
systems and industrial control. It follows the DTU *Wind Energy* online course.

## License

MIT, see [LICENSE](LICENSE).
