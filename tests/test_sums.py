import pytest

from cousin import sums


def test_adding_days_crosses_the_year():
    assert sums.add_days("2026-12-26", 7) == "2 January 2027, a Saturday (2027-01-02)"


def test_counting_days():
    assert sums.count_days("2026-02-11", "2026-12-26") == "318 days"


@pytest.mark.parametrize("day,after,until,expected", [
    (1, "2026-02-11", "2026-12-26", "10 charges of $39.00 = $390.00"),   # March to December
    (1, "2026-12-01", "2027-01-01", "1 charge of $39.00 = $39.00"),     # the first day itself does not count, the last does
    (31, "2026-01-31", "2026-04-30", "3 charges of $39.00 = $117.00"),   # 28 February, 31 March, 30 April
    (15, "2026-06-20", "2026-07-10", "0 charges of $39.00 = $0.00"),
])
def test_monthly_cost(day, after, until, expected):
    assert sums.monthly_cost("$39.00", day, after, until) == expected


def test_adding_up_money_has_no_rounding_errors():
    assert sums.add_up(["31.00", "-25.00", "31", "-$25.00", "0.10", "0.20"]) == "$12.30"


def test_invented_numbers_are_caught():
    known = "Monthly fee: $39.00. Start date: 1 February 2026. Notice: 2 January 2027 (2027-01-02)"
    assert sums.made_up("You take $39 on 1 February and it ends on January 2.", known) == []
    assert sums.made_up("Please return $41.50 by 3 March 2027.", known) == ["$41.50", "3 March"]
