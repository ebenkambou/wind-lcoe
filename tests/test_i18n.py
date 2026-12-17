from lcoe.i18n import LABELS, NNBSP, TEXT, in_sentence, num, pct, value_text


def test_both_languages_have_the_same_keys():
    assert TEXT["en"].keys() == TEXT["fr"].keys()
    assert LABELS["en"].keys() == LABELS["fr"].keys()


def test_number_formats():
    assert num(1234.56, 1, "en") == "1,234.6"
    assert num(1234.56, 1, "fr") == f"1{NNBSP}234,6"
    assert num(-3.1, 1, "en", sign=True) == "−3.1"
    assert pct(0.34, 1, "fr") == f"34,0{NNBSP}%"
    assert pct(0.2, 0, "en", sign=True) == "+20%"


def test_units_and_labels():
    assert value_text("opex_per_kw_year", 40, "USD", "fr") == "40 USD/kW/an"
    assert value_text("lifetime_years", 25, "USD", "fr") == "25 ans"
    assert in_sentence("capex_per_kw", "en") == "CAPEX"
    assert in_sentence("capacity_factor", "fr") == "facteur de charge"
