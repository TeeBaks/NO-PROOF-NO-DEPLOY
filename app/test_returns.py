from decimal import Decimal
from pathlib import Path

import pytest

from returns import parse_month, proof, read_csv, totals

GOOD = {"account": "Margin 1", "year": "2026", "month": "january",
        "gain_loss": "-150.00", "interest_usd": "10", "interest_cad": ""}


def sample():
    return read_csv((Path(__file__).parent / "sample_returns.csv").read_text())


def test_one_month():
    assert parse_month(GOOD) == ("Margin 1", 2026, 1, Decimal("-150.00"), Decimal("10.00"), Decimal("0.00"))


@pytest.mark.parametrize("change", [
    {"account": " "}, {"account": "a\nb"}, {"account": "x" * 61}, {"year": "26"}, {"year": "²"},
    {"month": "Juin"}, {"gain_loss": "abc"}, {"gain_loss": "NaN"}, {"gain_loss": "1.234"},
    {"gain_loss": "1e12"}, {"interest_usd": "-5"},
])
def test_bad_input_is_refused(change):
    with pytest.raises(ValueError):
        parse_month(GOOD | change)


def test_sample_totals():
    t = totals(sample())
    assert t["months"] == 12
    assert t["gain_loss"] == Decimal("1111.00")
    assert t["interest_usd"] == Decimal("66.10")
    assert t["interest_cad"] == Decimal("2.25")
    assert t["net_usd"] == Decimal("1044.90")


def test_order_does_not_change_the_proof():
    assert proof(sample()) == proof(sample()[::-1])


def test_missing_month_changes_the_proof():
    assert proof(sample()) != proof(sample()[:-1])


def test_two_mistakes_that_cancel_out_are_caught():
    rows = sample()
    wrong = list(rows)
    wrong[0] = rows[0][:3] + (rows[0][3] + 100,) + rows[0][4:]
    wrong[1] = rows[1][:3] + (rows[1][3] - 100,) + rows[1][4:]
    assert totals(wrong) == totals(rows)
    assert proof(wrong) != proof(rows)


def test_csv_error_names_the_line():
    with pytest.raises(ValueError, match="line 3"):
        read_csv("account,year,month,gain_loss,interest_usd,interest_cad\n"
                 "A,2026,May,1,0,0\nA,2026,Mai,1,0,0\n")
