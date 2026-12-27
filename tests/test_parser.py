import pytest

from parser import parse_posting


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("€40,000–50,000 per year", (40000, 50000, "EUR", "year")),
        ("Salario: 40.000 - 50.000 € brutos anuales", (40000, 50000, "EUR", "year")),
        ("$120,000.00 to $150,000.00", (120000, 150000, "USD", "year")),
        ("40–50k €", (40000, 50000, "EUR", "year")),
        ("£45k", (45000, 45000, "GBP", "year")),
        ("Up to €50k", (None, 50000, "EUR", "year")),
        ("Hasta 50.000 euros", (None, 50000, "EUR", "year")),
        ("From €45,000", (45000, None, "EUR", "year")),
        ("3.000€ al mes", (3000, 3000, "EUR", "month")),
        ("$300/day", (300, 300, "USD", "day")),
        ("12,50 € por hora", (12.5, 12.5, "EUR", "hour")),
        ("€45,000, 3 days a week in the office", (45000, 45000, "EUR", "year")),
        ("We raised €50M. Salary: €45,000", (45000, 45000, "EUR", "year")),
    ],
)
def test_salary(text, expected):
    salary = parse_posting(text).salary
    assert (salary.min, salary.max, salary.currency, salary.period) == expected


@pytest.mark.parametrize("text", ["Competitive salary", "We have 5,000 employees"])
def test_salary_not_found(text):
    assert parse_posting(text).salary is None
