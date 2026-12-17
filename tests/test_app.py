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


def test_other_currency_warns_and_drops_irena_reference():
    at = run(currency="mad", capex=10000.0, opex=400.0)
    assert not at.exception
    assert any("not converted" in w.value for w in at.warning)
    assert "MAD/MWh" in html(at)
    assert "34 USD/MWh" not in html(at)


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
