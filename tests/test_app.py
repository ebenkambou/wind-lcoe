"""Headless runs of the Streamlit app (no browser needed)."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


def run(**state) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    for key, value in state.items():
        at.session_state[key] = value
    return at.run()


def html(at: AppTest) -> str:
    return "\n".join(m.value for m in at.markdown)


def test_base_case_runs_and_shows_lcoe():
    at = run()
    assert not at.exception
    assert "43.4<span" in html(at)
    assert "34 USD/MWh" in html(at)  # IRENA reference shown in USD


def test_supported_currency_converts_base_case_at_2024_rate():
    at = run()
    at.text_input(key="currency").set_value("mad").run()
    assert not at.exception
    assert at.session_state["capex"] == pytest.approx(1041 * 9.94235921679198)
    assert at.session_state["cost_currency"] == "MAD"
    assert any("9.9424 MAD" in c.value for c in at.caption)
    page = html(at)
    assert "431.7<span" in page and "MAD/MWh" in page  # 43.42 USD/MWh x 9.9424
    assert "34 USD/MWh" in page and "338 MAD/MWh" in page
    at.text_input(key="currency").set_value("EUR").run()  # MAD -> EUR goes through USD
    assert at.session_state["capex"] == pytest.approx(1041 / 1.08238046875)


def test_unsupported_currency_asks_for_own_costs():
    at = run()
    at.text_input(key="currency").set_value("XOF").run()
    assert not at.exception
    assert at.session_state["capex"] == pytest.approx(1041)
    assert any("still in USD" in w.value for w in at.warning)
    assert "34 USD/MWh" not in html(at)
    at.number_input(key="capex").set_value(650000.0).run()
    assert not at.warning
    assert at.session_state["cost_currency"] == "XOF"


def test_invalid_currency_falls_back_to_usd():
    at = run(currency="1$")
    assert not at.exception
    assert at.error and "three-letter" in at.error[0].value


@pytest.mark.parametrize("state", [
    {"cf": 60.0, "rate": 0.0, "lifetime": 40},
    {"cf": 10.0, "rate": 15.0, "lifetime": 10},
    {"capex": 0.0, "opex": 0.0},
])
def test_extreme_inputs_do_not_crash(state):
    at = run(**state)
    assert not at.exception


def test_french_interface():
    at = run(lang="fr")
    assert not at.exception
    page = html(at)
    assert "Coût actualisé de l’énergie" in page
    assert "43,4<span" in page  # decimal comma
    assert "Revenir au cas de base" in [b.label for b in at.button]


def test_language_from_query_parameter():
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["lang"] = "fr"
    at.run()
    assert not at.exception
    assert "Coût actualisé" in html(at)


def test_switching_language_keeps_slider_values():
    at = run(cf=40.0, rate=5.0, lifetime=30)
    at.session_state["lang"] = "fr"
    at.run()
    assert not at.exception
    assert [s.value for s in at.select_slider] == [40.0, 5.0, 30]
