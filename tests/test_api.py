import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


@pytest.mark.parametrize("text", ["", "  \n ", "x" * 50_001])
def test_rejects_empty_or_oversized_text(text):
    assert client.post("/parse", json={"text": text}).status_code == 422


def test_rejects_missing_text():
    assert client.post("/parse", json={}).status_code == 422


def test_accepts_text_at_the_size_limit():
    assert client.post("/parse", json={"text": "x" * 50_000}).status_code == 200


def test_returns_every_field_as_json():
    text = """Backend developer, remote

3–5 years of experience. €40,000–50,000 per year.

Requirements:
- Python

Nice to have:
- Kubernetes

About us
We run on AWS.
"""
    response = client.post("/parse", json={"text": text})
    assert response.status_code == 200
    assert response.json() == {
        "salary": {"min": 40000, "max": 50000, "currency": "EUR", "period": "year"},
        "seniority": {"level": "mid", "inferred_from_years": True},
        "remote_policy": "remote",
        "tech_stack": {
            "required": ["Python"],
            "preferred": ["Kubernetes"],
            "unspecified": ["AWS"],
        },
    }


def test_returns_null_or_empty_when_nothing_is_found():
    response = client.post("/parse", json={"text": "Hello"})
    assert response.json() == {
        "salary": None,
        "seniority": None,
        "remote_policy": None,
        "tech_stack": {"required": [], "preferred": [], "unspecified": []},
    }
