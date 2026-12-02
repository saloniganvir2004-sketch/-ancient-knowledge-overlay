import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from backend.app import app

client = TestClient(app)


def test_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "running"
    assert "collection" in data


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["vector_dimensions"] == 384


def test_categories_endpoint():
    res = client.get("/categories")
    assert res.status_code == 200
    cats = res.json()
    assert isinstance(cats, list)
    expected = {"architecture", "astronomy", "ayurveda", "governance", "metallurgy", "vedic_math"}
    assert expected.issubset(set(cats))


def test_query_endpoint_valid():
    res = client.post("/query", json={"query": "Arthashastra governance principles", "limit": 3})
    assert res.status_code == 200
    data = res.json()
    assert "answer" in data
    assert "grounded" in data
    assert "sources" in data
    assert "matches" in data


def test_chat_endpoint_valid():
    res = client.post("/chat", json={"question": "What is the Sulba Sutras?", "category": "vedic_math"})
    assert res.status_code == 200
    data = res.json()
    assert "answer" in data
    assert "grounded" in data
    assert "sources" in data


def test_empty_query_rejected():
    res = client.post("/query", json={"query": ""})
    assert res.status_code == 422  # Pydantic validation error

    res_spaces = client.post("/query", json={"query": "    "})
    assert res_spaces.status_code == 422


def test_invalid_category_handled():
    res = client.post("/query", json={"query": "iron pillar", "category": "non_existent_category"})
    assert res.status_code == 200
    data = res.json()
    assert data["grounded"] is False
    assert "not provide sufficient evidence" in data["answer"].lower()
