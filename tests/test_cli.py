import pytest

from lcoe.cli import _nice_step, main, report
from lcoe.defaults import BASE_CASE
from lcoe.model import lcoe


def test_default_currency_is_usd(capsys):
    assert main(["--no-charts"]) == 0
    out = capsys.readouterr().out
    assert "43.4 USD/MWh" in out
    assert "IRENA" in out


def test_other_currency_requires_capex_and_opex(capsys):
    with pytest.raises(SystemExit):
        main(["--currency", "MAD", "--no-charts"])
    assert "give --capex and --opex in MAD" in capsys.readouterr().err


def test_other_currency_labels_only(capsys):
    # Illustrative values: the LCOE is the same number whatever the currency label.
    assert main(["--currency", "mad", "--capex", "1041", "--opex", "40", "--no-charts"]) == 0
    out = capsys.readouterr().out
    assert "43.4 MAD/MWh" in out
    assert "USD" not in out
    assert "IRENA" not in out


def test_invalid_currency_code():
    with pytest.raises(SystemExit):
        main(["--currency", "DIRHAM", "--capex", "1", "--opex", "1", "--no-charts"])


def test_report_matches_model():
    assert f"{lcoe(BASE_CASE):.1f} EUR/MWh" in report(BASE_CASE, "EUR")


@pytest.mark.parametrize("target, step", [(208.2, 200), (2000, 2000), (2600, 2500), (340, 250), (420, 500), (130, 100)])
def test_nice_step(target, step):
    assert _nice_step(target) == pytest.approx(step)
