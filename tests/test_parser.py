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
        ("€45,000 and 25 days of holiday", (45000, 45000, "EUR", "year")),
        ("Up to: €50k", (None, 50000, "EUR", "year")),
        ("Hasta un máximo de 45.000€", (None, 45000, "EUR", "year")),
        ("Salario mensual: 2.500€", (2500, 2500, "EUR", "month")),
        ("300€ diarios", (300, 300, "EUR", "day")),
        ("25 €/h", (25, 25, "EUR", "hour")),
        ("3 days remote, €45,000", (45000, 45000, "EUR", "year")),
        ("€40 000 - €50 000", (40000, 50000, "EUR", "year")),
        ("45000EUR", (45000, 45000, "EUR", "year")),
    ],
)
def test_salary(text, expected):
    salary = parse_posting(text).salary
    assert (salary.min, salary.max, salary.currency, salary.period) == expected


@pytest.mark.parametrize("text", ["Competitive salary", "We have 5,000 employees"])
def test_salary_not_found(text):
    assert parse_posting(text).salary is None


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("Senior engineer, you'll mentor juniors", "senior"),
        ("Desarrollador Sr. en Madrid", "senior"),
        ("Programador júnior", "junior"),
        ("Mid-level developer", "mid"),
        ("Software engineering internship", "intern"),
        ("Buscamos becario", "intern"),
        ("Tech Lead", "lead"),
        ("Staff Software Engineer", "staff"),
        ("Principal Engineer", "principal"),
        ("Ingeniero principal", "principal"),
        ("Principal Machine Learning Engineer", "principal"),
        ("Mid/Senior Developer", "mid"),
        ("Lead / Senior Engineer", "lead"),
        ("Junior developer, 5 years of experience", "junior"),
    ],
)
def test_seniority_from_words(text, level):
    seniority = parse_posting(text).seniority
    assert (seniority.level, seniority.inferred_from_years) == (level, False)


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("1 year of experience", "junior"),
        ("2 years of experience", "mid"),
        ("3–5 years of experience", "mid"),
        ("Between 3 and 5 years of experience", "mid"),
        ("Entre 3 y 5 años de experiencia", "mid"),
        ("4 años de experiencia", "mid"),
        ("5+ years of professional experience", "senior"),
        ("Experiencia: mínimo 5 años", "senior"),
    ],
)
def test_seniority_from_years(text, level):
    seniority = parse_posting(text).seniority
    assert (seniority.level, seniority.inferred_from_years) == (level, True)


@pytest.mark.parametrize(
    "text",
    [
        "Developer",
        "20 years in business",
        "Build internal tools with our staff. You will lead projects",
        "Tu función principal será programar con buenas prácticas",
        "Tu función principal como desarrollador será programar",
    ],
)
def test_seniority_not_found(text):
    assert parse_posting(text).seniority is None


@pytest.mark.parametrize(
    ("text", "policy"),
    [
        ("Remote, but only within Spain", "remote"),
        ("Remote-first, office once a month", "remote"),
        ("Remote or hybrid, you choose", "remote"),
        ("Teletrabajo 100%", "remote"),
        ("Hybrid, 2 days remote", "hybrid"),
        ("Modelo híbrido", "hybrid"),
        ("On-site in Berlin", "on-site"),
        ("Work on site in Berlin", "on-site"),
        ("Trabajo presencial en Madrid", "on-site"),
        ("Python developer", None),
    ],
)
def test_remote_policy(text, policy):
    assert parse_posting(text).remote_policy == policy


@pytest.mark.parametrize(
    ("text", "required", "preferred", "unspecified"),
    [
        ("We use Python and AWS", [], [], ["AWS", "Python"]),
        ("Must have Python. Kubernetes is a plus.", ["Python"], ["Kubernetes"], []),
        ("Must have Python, Kubernetes is a plus", ["Python"], ["Kubernetes"], []),
        ("Python (required), Kafka (preferred)", ["Python"], ["Kafka"], []),
        ("Preferred requirements: Java, Kafka", [], ["Java", "Kafka"], []),
        ("Must-haves:\n- Python\nNice to haves\n- Kafka", ["Python"], ["Kafka"], []),
        ("Requirements\nEnglish B2\nPython\nDocker", ["Docker", "Python"], [], []),
        ("Requirements\n1. Good English\n2. Python", ["Python"], [], []),
        ("Requirements\n- Python\nBenefits\n- AWS training", ["Python"], [], ["AWS"]),
        ("Docker es un plus", [], ["Docker"], []),
        (
            "Requirements:\n- Python\n- Postgres\n\nNice to have\n- K8s\n\nBenefits\nLearn Docker with us.",
            ["PostgreSQL", "Python"],
            ["Kubernetes"],
            ["Docker"],
        ),
        (
            "## Requisitos\n* Java\n## Valorable\n* React",
            ["Java"],
            ["React"],
            [],
        ),
        ("We love Python.\nNice to have: Python\nRequired: Python", ["Python"], [], []),
        ("C++, C#, .NET and Node.js", [], [], [".NET", "C#", "C++", "Node.js"]),
        ("JavaScript", [], [], ["JavaScript"]),
        ("Good communication", [], [], []),
    ],
)
def test_tech_stack(text, required, preferred, unspecified):
    stack = parse_posting(text).tech_stack
    assert stack.required == required
    assert stack.preferred == preferred
    assert stack.unspecified == unspecified
