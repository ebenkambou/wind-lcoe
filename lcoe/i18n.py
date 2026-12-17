"""English and French text for the web app, with number formatting per language.

French follows the usual typography: decimal comma, narrow no-break space as
thousands separator and before % and units, and a true minus sign.
"""

from __future__ import annotations

LANGUAGES = {"en": "English", "fr": "Français"}
NNBSP = " "  # narrow no-break space


def num(value: float, decimals: int = 1, lang: str = "en", sign: bool = False) -> str:
    text = f"{value:{'+' if sign else ''},.{decimals}f}"
    if lang == "fr":
        text = text.replace(",", NNBSP).replace(".", ",")
    return text.replace("-", "−")


def pct(fraction: float, decimals: int = 0, lang: str = "en", sign: bool = False) -> str:
    return num(fraction * 100, decimals, lang, sign) + (f"{NNBSP}%" if lang == "fr" else "%")


LABELS = {
    "en": {
        "capex_per_kw": "CAPEX",
        "opex_per_kw_year": "OPEX",
        "capacity_factor": "Capacity factor",
        "lifetime_years": "Lifetime",
        "discount_rate": "Discount rate",
    },
    "fr": {
        "capex_per_kw": "CAPEX",
        "opex_per_kw_year": "OPEX",
        "capacity_factor": "Facteur de charge",
        "lifetime_years": "Durée de vie",
        "discount_rate": "Taux d’actualisation",
    },
}


def label(field: str, lang: str) -> str:
    return LABELS[lang][field]


def in_sentence(field: str, lang: str) -> str:
    """Label inside a sentence: lower case, except acronyms such as CAPEX."""
    text = label(field, lang)
    return text if text.isupper() else text[0].lower() + text[1:]


def value_text(field: str, value: float, currency: str, lang: str) -> str:
    """Input value with its unit, e.g. 1,041 USD/kW or 1 041 USD/kW."""
    year = "an" if lang == "fr" else "yr"
    if field == "capex_per_kw":
        return f"{num(value, 0, lang)} {currency}/kW"
    if field == "opex_per_kw_year":
        return f"{num(value, 0, lang)} {currency}/kW/{year}"
    if field in ("capacity_factor", "discount_rate"):
        return pct(value, 1, lang)
    if field == "lifetime_years":
        return f"{value:.0f} {'ans' if lang == 'fr' else 'yr'}"
    return num(value, 1, lang)


TEXT = {
    "en": {
        "page_title": "Wind LCOE calculator",
        "side_title": "Project inputs",
        "side_sub": "Base case: IRENA 2024 global averages and stated assumptions.",
        "language": "Language",
        "currency": "Currency",
        "currency_help": "Three-letter code. USD, EUR and MAD convert the base case at the 2024 average "
                         "exchange rate; for any other code, enter your own costs.",
        "currency_bad": "Use a three-letter code, e.g. USD, EUR, MAD.",
        "converted": "Base case converted at the 2024 average rate: 1 USD = {rate} {cur} ({src}). It is the "
                     "same average project expressed in {cur}, not a local cost estimate.",
        "no_rate": "The costs are still in {from_cur}: this tool converts only between USD, EUR and MAD. "
                   "Enter CAPEX and OPEX in {cur}.",
        "ref_conv": " At the 2024 average rate this is about <b>{v} {cur}/MWh</b>.",
        "converted_short": " (converted at the 2024 average rate)",
        "costs": "Costs",
        "capex": "CAPEX ({cur}/kW)",
        "capex_help": "Total installed cost per kW, paid at the start (year 0).",
        "opex": "OPEX ({cur}/kW/yr)",
        "opex_help": "Fixed operation and maintenance cost per kW and per year.",
        "resource": "Resource and finance",
        "cf": "Capacity factor",
        "cf_help": "Average output as a share of full-power output over a year.",
        "rate": "Real discount rate",
        "rate_help": "Cost of capital in real terms (WACC).",
        "lifetime": "Lifetime",
        "years": "{n} years",
        "capacity": "Capacity (MW)",
        "capacity_help": "Sets energy and total costs. It does not change the LCOE.",
        "reset": "Reset to base case",
        "invalid": "Invalid input: {err}",
        "eyebrow": "Onshore wind · Project economics",
        "title": "Levelised cost of energy",
        "lede": "The constant price per MWh at which a wind project recovers all its costs and pays its cost of "
                "capital over its life. Change the inputs in the side panel: every figure and chart updates.",
        "delta": "{d} vs base case ({b})",
        "per_kwh": "{v} {cur} per kWh",
        "split": "Cost split",
        "energy": "Annual energy",
        "total_capex": "Total CAPEX",
        "opex_year": "OPEX {v} {cur} per year",
        "million": "M", "billion": "bn", "thousand": "k",
        "ref": 'Reference: <b>{irena} USD/MWh</b>, the global weighted average for onshore wind commissioned in '
               '2024 (<a href="{url}" target="_blank">IRENA, 2025</a>). It is not an input of this model; the '
               "Method tab explains the gap.",
        "ref_other": "Costs in {cur} as entered. No comparison with IRENA figures, which are in USD.",
        "zero": "With CAPEX and OPEX both at zero the LCOE is zero, so there is nothing to compare. Enter a cost "
                "above zero to see the sensitivity charts.",
        "tabs": ["Sensitivity", "Input sweep", "CAPEX × capacity factor", "Method and sources"],
        "data": "Data",
        "swipe": "Swipe sideways to see the whole chart →",
        "download": "Download CSV",
        "swing": "Change applied to each input",
        "tornado_take": "With ±{s} on each input, one at a time, <b>{name}</b> moves the LCOE the most: from "
                        "{lo} to {hi} {cur}/MWh.",
        "tornado_note": "Each bar moves one input while the others stay at the values in the side panel. "
                        "Interactions between inputs are not shown here; see the CAPEX × capacity factor tab.",
        "spider_take": "The capacity factor acts asymmetrically because energy is in the denominator: <b>20% "
                       "less wind output raises the LCOE by {up}</b>, while 20% more lowers it by only {down}.",
        "spider_note": "Lifetime is left out: its effect flattens beyond about 25 years. Hover the chart to read "
                       "every line at one change.",
        "grid_take": "The two inputs that matter most, moved together. A costlier project on a windier site can "
                     "beat a cheaper one on an average site.",
        "grid_note": "LCOE in {cur}/MWh. The outlined cell is the current case.",
        "grid_irena": " For scale, IRENA reports 5th to 95th percentile installed costs of {p5} to {p95} {cur}/kW "
                      "for onshore wind in 2024{conv}.",
        "formula": "Formula",
        "formula_text": "Costs and energy are both discounted, so the LCOE is the constant price per MWh that "
                        "makes the project’s net present value zero at the discount rate <i>r</i>.",
        "formula_points": [
            "CAPEX is paid at year 0; OPEX and energy come at the end of each year 1 to <i>N</i>.",
            "All values are in real terms (no inflation), with no degradation, taxes or subsidies.",
            "The test suite checks the result against the annuity form: LCOE = (CAPEX × CRF + OPEX) / E.",
        ],
        "why": "Why the base case gives {b} and not IRENA’s {irena}",
        "why_text": "IRENA’s value is a global average weighted by installed capacity, and China made up most of "
                    "the 2024 additions, at lower costs. The OPEX and discount rate used here are assumptions, "
                    "not IRENA’s. The gap is a difference of inputs, not of method.",
        "limits": "Limits",
        "limits_points": [
            "Not a selling price or a profitability study.",
            "No curtailment, no grid costs beyond CAPEX, no value of the energy at different hours.",
            "One-at-a-time sensitivity only: no probabilistic risk analysis.",
        ],
        "inputs": "Base-case inputs",
        "col_input": "Input", "col_value": "Value", "col_source": "Source",
        "src_irena": "IRENA 2024, global weighted average",
        "src_opex": "Assumption, within IRENA’s 20–93 range",
        "src_assumption": "Assumption",
        "src_rate": "Assumption, real WACC",
        "src_capacity": "Assumption, does not change the LCOE",
        "capacity_label": "Capacity",
        "references": "References",
        "ref_irena": "IRENA (2025), <a href=\"{url}\" target=\"_blank\">Renewable Power Generation Costs in "
                     "2024</a>, International Renewable Energy Agency, Abu Dhabi.",
        "ref_code": "Source code, tests and the command-line version: "
                    "<a href=\"{url}\" target=\"_blank\">github.com/ebenkambou/wind-lcoe</a>.",
        "foot": "Learning project. Every input is sourced or marked as an assumption. "
                "<a href=\"{repo}\" target=\"_blank\">Source on GitHub</a> · MIT licence · "
                "Data: <a href=\"{irena}\" target=\"_blank\">IRENA (2025)</a>",
        # charts
        "lowers": "Lowers the LCOE", "raises": "Raises the LCOE",
        "base_case": "Base case", "change_in_input": "Change in input",
        "tt_input": "Input", "tt_value": "Value", "tt_vs_base": "vs base case",
        # data tables
        "t_low_value": "Value at −{s}", "t_high_value": "Value at +{s}",
        "t_lcoe_low": "LCOE at −{s}", "t_lcoe_high": "LCOE at +{s}", "t_range": "Range",
        "t_change": "Change in input", "t_input_value": "Input value", "t_lcoe_change": "Change in LCOE",
    },
    "fr": {
        "page_title": "Calculateur de LCOE éolien",
        "side_title": "Paramètres du projet",
        "side_sub": "Cas de base : moyennes mondiales IRENA 2024 et hypothèses indiquées.",
        "language": "Langue",
        "currency": "Devise",
        "currency_help": "Code à trois lettres. USD, EUR et MAD convertissent le cas de base au taux de change "
                         "moyen de 2024 ; pour tout autre code, saisissez vos propres coûts.",
        "currency_bad": "Utilisez un code à trois lettres, par exemple USD, EUR, MAD.",
        "converted": "Cas de base converti au taux moyen de 2024 : 1 USD = {rate} {cur} ({src}). C’est le même "
                     "projet moyen exprimé en {cur}, pas une estimation de coût locale.",
        "no_rate": "Les coûts sont encore en {from_cur} : cet outil ne convertit qu’entre USD, EUR et MAD. "
                   "Saisissez le CAPEX et l’OPEX en {cur}.",
        "ref_conv": " Au taux moyen de 2024, cela fait environ <b>{v} {cur}/MWh</b>.",
        "converted_short": " (convertis au taux moyen de 2024)",
        "costs": "Coûts",
        "capex": "CAPEX ({cur}/kW)",
        "capex_help": "Coût total d’installation par kW, payé au départ (année 0).",
        "opex": "OPEX ({cur}/kW/an)",
        "opex_help": "Coût fixe d’exploitation et de maintenance par kW et par an.",
        "resource": "Ressource et financement",
        "cf": "Facteur de charge",
        "cf_help": "Production moyenne rapportée à la production à pleine puissance sur un an.",
        "rate": "Taux d’actualisation réel",
        "rate_help": "Coût du capital hors inflation (WACC).",
        "lifetime": "Durée de vie",
        "years": "{n} ans",
        "capacity": "Puissance (MW)",
        "capacity_help": "Fixe l’énergie et les coûts totaux. Elle ne change pas le LCOE.",
        "reset": "Revenir au cas de base",
        "invalid": "Saisie invalide : {err}",
        "eyebrow": "Éolien terrestre · Économie de projet",
        "title": "Coût actualisé de l’énergie",
        "lede": "Le prix constant par MWh qui permet à un parc éolien de couvrir tous ses coûts et de rémunérer "
                "son capital sur toute sa durée de vie. Modifiez les paramètres dans le panneau latéral : chiffres "
                "et graphiques se mettent à jour.",
        "delta": "{d} par rapport au cas de base ({b})",
        "per_kwh": "{v} {cur} par kWh",
        "split": "Répartition des coûts",
        "energy": "Énergie annuelle",
        "total_capex": "CAPEX total",
        "opex_year": "OPEX {v} {cur} par an",
        "million": "M", "billion": "Md", "thousand": "k",
        "ref": "Référence : <b>{irena} USD/MWh</b>, la moyenne mondiale pondérée de l’éolien terrestre mis en "
               "service en 2024 (<a href=\"{url}\" target=\"_blank\">IRENA, 2025</a>). Ce n’est pas une entrée "
               "du modèle ; l’onglet Méthode explique l’écart.",
        "ref_other": "Coûts en {cur}, tels que saisis. Pas de comparaison avec les chiffres de l’IRENA, "
                     "exprimés en USD.",
        "zero": "Avec un CAPEX et un OPEX nuls, le LCOE est nul : il n’y a rien à comparer. Saisissez un coût "
                "supérieur à zéro pour voir les graphiques de sensibilité.",
        "tabs": ["Sensibilité", "Balayage des entrées", "CAPEX × facteur de charge", "Méthode et sources"],
        "data": "Données",
        "swipe": "Faites glisser sur le côté pour voir tout le graphique →",
        "download": "Télécharger le CSV",
        "swing": "Variation appliquée à chaque entrée",
        "tornado_take": "Avec ±{s} sur chaque entrée, une à la fois, c’est <b>{name}</b> qui fait le plus varier "
                        "le LCOE : de {lo} à {hi} {cur}/MWh.",
        "tornado_note": "Chaque barre fait varier une seule entrée, les autres restant aux valeurs du panneau "
                        "latéral. Les interactions entre entrées ne sont pas montrées ici ; voir l’onglet "
                        "CAPEX × facteur de charge.",
        "spider_take": "Le facteur de charge agit de façon asymétrique, car l’énergie est au dénominateur : "
                       "<b>20 % de production en moins augmente le LCOE de {up}</b>, alors que 20 % en plus ne le "
                       "baisse que de {down}.",
        "spider_note": "La durée de vie n’est pas tracée : son effet s’aplatit au-delà d’environ 25 ans. Survolez "
                       "le graphique pour lire toutes les courbes à une même variation.",
        "grid_take": "Les deux entrées les plus influentes, modifiées ensemble. Un projet plus cher sur un site "
                     "plus venté peut battre un projet moins cher sur un site moyen.",
        "grid_note": "LCOE en {cur}/MWh. La case encadrée correspond au cas actuel.",
        "grid_irena": " Pour situer, l’IRENA indique des coûts d’installation de {p5} à {p95} {cur}/kW (5e et 95e "
                      "centiles) pour l’éolien terrestre en 2024{conv}.",
        "formula": "Formule",
        "formula_text": "Les coûts et l’énergie sont tous deux actualisés : le LCOE est donc le prix constant par "
                        "MWh qui rend nulle la valeur actuelle nette du projet au taux d’actualisation <i>r</i>.",
        "formula_points": [
            "Le CAPEX est payé à l’année 0 ; l’OPEX et l’énergie arrivent à la fin de chaque année, de 1 à <i>N</i>.",
            "Toutes les valeurs sont hors inflation, sans dégradation, impôts ni subventions.",
            "Les tests comparent le résultat à la forme par annuité : LCOE = (CAPEX × CRF + OPEX) / E.",
        ],
        "why": "Pourquoi le cas de base donne {b} et non les {irena} de l’IRENA",
        "why_text": "La valeur de l’IRENA est une moyenne mondiale pondérée par la puissance installée, et la Chine "
                    "représente l’essentiel des mises en service de 2024, à des coûts plus bas. L’OPEX et le taux "
                    "d’actualisation utilisés ici sont des hypothèses, pas ceux de l’IRENA. L’écart vient des "
                    "entrées, pas de la méthode.",
        "limits": "Limites",
        "limits_points": [
            "Ce n’est ni un prix de vente ni une étude de rentabilité.",
            "Pas d’écrêtement, pas de coûts de réseau au-delà du CAPEX, pas de valeur de l’énergie selon l’heure.",
            "Sensibilité une entrée à la fois uniquement : pas d’analyse de risque probabiliste.",
        ],
        "inputs": "Entrées du cas de base",
        "col_input": "Entrée", "col_value": "Valeur", "col_source": "Source",
        "src_irena": "IRENA 2024, moyenne mondiale pondérée",
        "src_opex": "Hypothèse, dans la fourchette IRENA de 20 à 93",
        "src_assumption": "Hypothèse",
        "src_rate": "Hypothèse, WACC réel",
        "src_capacity": "Hypothèse, sans effet sur le LCOE",
        "capacity_label": "Puissance",
        "references": "Références",
        "ref_irena": "IRENA (2025), <a href=\"{url}\" target=\"_blank\">Renewable Power Generation Costs in "
                     "2024</a>, Agence internationale pour les énergies renouvelables, Abou Dhabi.",
        "ref_code": "Code source, tests et version en ligne de commande : "
                    "<a href=\"{url}\" target=\"_blank\">github.com/ebenkambou/wind-lcoe</a>.",
        "foot": "Projet d’apprentissage. Chaque entrée est sourcée ou signalée comme hypothèse. "
                "<a href=\"{repo}\" target=\"_blank\">Code sur GitHub</a> · Licence MIT · "
                "Données : <a href=\"{irena}\" target=\"_blank\">IRENA (2025)</a>",
        "lowers": "Baisse le LCOE", "raises": "Augmente le LCOE",
        "base_case": "Cas de base", "change_in_input": "Variation de l’entrée",
        "tt_input": "Entrée", "tt_value": "Valeur", "tt_vs_base": "vs cas de base",
        "t_low_value": "Valeur à −{s}", "t_high_value": "Valeur à +{s}",
        "t_lcoe_low": "LCOE à −{s}", "t_lcoe_high": "LCOE à +{s}", "t_range": "Écart",
        "t_change": "Variation de l’entrée", "t_input_value": "Valeur de l’entrée",
        "t_lcoe_change": "Variation du LCOE",
    },
}
