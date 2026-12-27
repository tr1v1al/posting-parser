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
