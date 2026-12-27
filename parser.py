import re
from typing import Literal

from pydantic import BaseModel

Currency = Literal["EUR", "USD", "GBP"]
Period = Literal["year", "month", "day", "hour"]
Level = Literal["intern", "junior", "mid", "senior", "lead", "staff", "principal"]
RemotePolicy = Literal["remote", "hybrid", "on-site"]


class Salary(BaseModel):
    min: int | float | None
    max: int | float | None
    currency: Currency
    period: Period


class Seniority(BaseModel):
    level: Level
    inferred_from_years: bool


class TechStack(BaseModel):
    required: list[str]
    preferred: list[str]
    unspecified: list[str]


class Posting(BaseModel):
    salary: Salary | None
    seniority: Seniority | None
    remote_policy: RemotePolicy | None
    tech_stack: TechStack


CURRENCIES: dict[str, Currency] = {
    "€": "EUR",
    "eur": "EUR",
    "euro": "EUR",
    "euros": "EUR",
    "$": "USD",
    "usd": "USD",
    "£": "GBP",
    "gbp": "GBP",
}
PERIODS: dict[Period, str] = {
    "year": r"years?|annum|año",
    "month": r"months?|mes",
    "day": r"days?|día",
    "hour": r"hours?|hr|h|hora",
}
PERIOD_ADJECTIVES: dict[Period, str] = {
    "year": r"yearly|annual(?:ly)?|anual(?:es)?",
    "month": r"monthly|mensual(?:es)?",
    "day": r"daily|diari[oa]s?",
    "hour": r"hourly",
}
CURRENCY = (
    "(?:"
    + "|".join(
        rf"(?<![a-z]){token}(?![a-z])" if token.isalpha() else re.escape(token)
        for token in CURRENCIES
    )
    + ")"
)
THOUSANDS_SEPARATOR = r"[., \u00a0\u202f]"
NUMBER = rf"(?>\d{{1,3}}(?:{THOUSANDS_SEPARATOR}\d{{3}})+(?!\d)|\d{{1,7}}(?:[.,]\d{{1,2}})?)(?!\d)"
MILLIONS = r"\s?(?:m|mm|bn|b|million|millones|billion)\b"


def _amount(name: str) -> str:
    return (
        rf"(?:(?P<before_{name}>{CURRENCY})\s?|(?<![\w.,]))"
        rf"(?P<number_{name}>{NUMBER})(?:[.,]00\b)?(?!{MILLIONS})"
        rf"(?:\s?(?P<k_{name}>k)\b)?(?:\s?(?P<after_{name}>{CURRENCY}))?"
    )


SALARY = re.compile(
    rf"(?P<low>{_amount('low')})(?:\s?(?:-|–|—|to|and|a|y|hasta)\s?{_amount('high')})?",
    re.IGNORECASE,
)
UP_TO = re.compile(
    r"\b(?:up to|hasta|maximum|máximo)\b\W{1,2}(?:de\s)?$", re.IGNORECASE
)
FROM = re.compile(
    r"\b(?:from|desde|minimum|mínimo)\b\W{1,2}(?:de\s)?$", re.IGNORECASE
)
PERIOD = re.compile(
    r"\W{0,3}(?:(?:gross|brutos?)\W{1,3})?(?:(?:per|an?|al|por|la)\s)?(?:"
    + "|".join(
        rf"(?P<{period}>{words}|{PERIOD_ADJECTIVES[period]})"
        for period, words in PERIODS.items()
    )
    + r")\b",
    re.IGNORECASE,
)
PERIOD_BEFORE = re.compile(
    r"\b(?:"
    + "|".join(rf"(?P<{period}>{words})" for period, words in PERIOD_ADJECTIVES.items())
    + r")\b[^.\n\d]{0,20}$",
    re.IGNORECASE,
)


def _to_number(number: str, thousands: str | None) -> int | float:
    if re.search(rf"{THOUSANDS_SEPARATOR}\d{{3}}", number):
        value = float(re.sub(THOUSANDS_SEPARATOR, "", number))
    else:
        value = float(number.replace(",", "."))
    if thousands:
        value *= 1000
    return int(value) if value.is_integer() else value


def _find_salary(text: str) -> Salary | None:
    for match in SALARY.finditer(text):
        currency = (
            match["before_low"]
            or match["after_low"]
            or match["before_high"]
            or match["after_high"]
        )
        if currency is None:
            continue

        start, end = match.span("low")
        low = _to_number(match["number_low"], match["k_low"] or match["k_high"])
        high = (
            _to_number(match["number_high"], match["k_high"])
            if match["number_high"]
            else low
        )
        if high < low:
            low = high = _to_number(match["number_low"], match["k_low"])
        elif match["number_high"]:
            end = match.end()

        if low == high and UP_TO.search(text, 0, start):
            low = None
        elif low == high and FROM.search(text, 0, start):
            high = None

        period = PERIOD.match(text, end) or PERIOD_BEFORE.search(text, 0, start)
        return Salary(
            min=low,
            max=high,
            currency=CURRENCIES[currency.lower()],
            period=period.lastgroup if period else "year",
        )
    return None


IN_TITLE = (
    r"(?=\s(?:\w+\s){0,2}"
    r"(?:engineer|developer|scientist|analyst|architect|designer|manager)\b"
    r"|\s?/\s?(?:junior|mid|senior|lead|staff|principal)\b)"
)
LEVELS: dict[Level, str] = {
    "intern": r"intern|internship|trainee|becari[oa]|en prácticas",
    "junior": r"junior|júnior|jr",
    "mid": rf"mid[- ]?level|mid[- ]senior|semi[- ]?senior|mid{IN_TITLE}",
    "senior": r"senior|sénior|sr",
    "lead": rf"(?:tech|technical|team|engineering)\slead|líder técnic[oa]|lead{IN_TITLE}",
    "staff": rf"staff{IN_TITLE}",
    "principal": rf"ingenier[oa] principal|principal{IN_TITLE}",
}
LEVEL = re.compile(
    "|".join(rf"\b(?P<{level}>{words})\b" for level, words in LEVELS.items()),
    re.IGNORECASE,
)
YEARS = (
    r"\b(?P<{name}>\d{{1,2}})\s?\+?(?:\s?(?:-|–|to|and|a|o|y)\s?\d{{1,2}})?\+?\s?"
    r"(?:years?|yrs?|años?)\b"
)
YEARS_OF_EXPERIENCE = re.compile(
    YEARS.format(name="before")
    + r"[^.\n]{0,40}\b(?:experience|experiencia)\b"
    + r"|\b(?:experience|experiencia)\b[^.\n\d]{0,20}"
    + YEARS.format(name="after"),
    re.IGNORECASE,
)


def _find_seniority(text: str) -> Seniority | None:
    if match := LEVEL.search(text):
        return Seniority(level=match.lastgroup, inferred_from_years=False)
    if match := YEARS_OF_EXPERIENCE.search(text):
        years = int(match["before"] or match["after"])
        level = "junior" if years < 2 else "mid" if years < 5 else "senior"
        return Seniority(level=level, inferred_from_years=True)
    return None


REMOTE_POLICIES: dict[RemotePolicy, str] = {
    "remote": r"remote|remotely|remot[oa]|teletrabajo|work from home",
    "hybrid": r"hybrid|h[ií]brid[oa]",
    "on-site": r"on[- ]?site|in[- ]office|presencial",
}


def _find_remote_policy(text: str) -> RemotePolicy | None:
    first_mentions = {
        match.start(): policy
        for policy, words in REMOTE_POLICIES.items()
        if (match := re.search(rf"\b(?:{words})\b", text, re.IGNORECASE))
    }
    return first_mentions[min(first_mentions)] if first_mentions else None


TECHNOLOGIES = {
    "Python": r"python",
    "Java": r"java",
    "JavaScript": r"javascript",
    "TypeScript": r"typescript",
    "Golang": r"golang",
    "Rust": r"rust",
    "C++": r"c\+\+",
    "C#": r"c#",
    ".NET": r"\.net",
    "PHP": r"php",
    "Ruby": r"ruby",
    "Kotlin": r"kotlin",
    "Swift": r"swift",
    "SQL": r"sql",
    "Node.js": r"node\.?js",
    "React": r"react(?:\.?js)?",
    "Angular": r"angular",
    "Vue": r"vue(?:\.?js)?",
    "Django": r"django",
    "Flask": r"flask",
    "FastAPI": r"fastapi",
    "Spring": r"spring(?: boot)?",
    "PostgreSQL": r"postgres(?:ql)?",
    "MySQL": r"mysql",
    "MongoDB": r"mongo(?:db)?",
    "Redis": r"redis",
    "Kafka": r"kafka",
    "Docker": r"docker",
    "Kubernetes": r"kubernetes|k8s",
    "AWS": r"aws|amazon web services",
    "Azure": r"azure",
    "GCP": r"gcp|google cloud",
}
PREFERRED = re.compile(
    r"\b(?:nice[- ]to[- ]haves?|preferred|bonus|(?:a|un) plus|desirable|optional"
    r"|deseables?|valorables?|valoramos|se valora|se valorará|opcional)\b",
    re.IGNORECASE,
)
REQUIRED = re.compile(
    r"\b(?:required|requirements?|must[- ]haves?"
    r"|requisitos?|imprescindibles?|necesarios?|obligatorios?)\b",
    re.IGNORECASE,
)
BULLET = re.compile(r"(?:[-*•–✓]|\d+[.)])\s")


def _find_technologies(text: str) -> set[str]:
    return {
        name
        for name, words in TECHNOLOGIES.items()
        if re.search(rf"(?<!\w)(?:{words})(?!\w)", text, re.IGNORECASE)
    }


def _is_heading(line: str, previous_line: str) -> bool:
    if BULLET.match(line) or line.endswith(".") or len(line.split()) > 5:
        return False
    return (
        not previous_line
        or bool(BULLET.match(previous_line))
        or line.startswith("#")
        or line.endswith(":")
        or bool(PREFERRED.search(line) or REQUIRED.search(line))
    )


def _find_tech_stack(text: str) -> TechStack:
    required: set[str] = set()
    preferred: set[str] = set()
    unspecified: set[str] = set()
    current_section = unspecified
    previous_line = ""

    for line in re.split(r"\n|(?<=\D[.;])\s", text):
        line = line.strip()
        has_both_markers = PREFERRED.search(line) and REQUIRED.search(line)
        line_group = None
        for part in line.split(",") if has_both_markers else [line]:
            if PREFERRED.search(part):
                line_group = preferred
            elif REQUIRED.search(part):
                line_group = required
            target = current_section if line_group is None else line_group
            target.update(_find_technologies(part))

        if line and not _find_technologies(line) and _is_heading(line, previous_line):
            current_section = unspecified if line_group is None else line_group
        previous_line = line

    return TechStack(
        required=sorted(required),
        preferred=sorted(preferred - required),
        unspecified=sorted(unspecified - required - preferred),
    )


def parse_posting(text: str) -> Posting:
    return Posting(
        salary=_find_salary(text),
        seniority=_find_seniority(text),
        remote_policy=_find_remote_policy(text),
        tech_stack=_find_tech_stack(text),
    )
