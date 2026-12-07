"""The token door: the service refuses to start without its secret, and refuses a request that does not carry it."""

import importlib
import json

import pytest
from fastapi.testclient import TestClient

from ml_starter.config import FEATURES, TARGET
from ml_starter.data import load_table
from ml_starter.export import save_model
from ml_starter.pipeline import build_pipeline

PEOPLE = load_table().head(400)
PIPELINE = build_pipeline(0.1).fit(PEOPLE[FEATURES], PEOPLE[TARGET])
PERSON = json.loads(PEOPLE.iloc[[0]][FEATURES].to_json(orient="records"))[0]


def load_secure():
    """The module as a fresh start would read it: the token is read when the module is imported."""
    import ml_starter.secure

    return importlib.reload(ml_starter.secure)


def test_the_service_will_not_start_without_its_token(monkeypatch):
    monkeypatch.delenv("API_TOKEN", raising=False)
    monkeypatch.delenv("API_TOKEN_FILE", raising=False)
    with pytest.raises(SystemExit, match="No token"):
        load_secure()


def test_an_empty_token_is_no_token(monkeypatch):
    monkeypatch.delenv("API_TOKEN_FILE", raising=False)
    monkeypatch.setenv("API_TOKEN", "")
    with pytest.raises(SystemExit, match="No token"):
        load_secure()


def test_the_token_can_come_from_a_file_and_the_file_wins(tmp_path, monkeypatch):
    (tmp_path / "api_token.txt").write_text("from-the-file\n")
    monkeypatch.setenv("API_TOKEN_FILE", str(tmp_path / "api_token.txt"))
    monkeypatch.setenv("API_TOKEN", "from-the-variable")
    assert load_secure().read_token() == b"from-the-file"


def test_an_empty_file_is_no_token(tmp_path, monkeypatch):
    (tmp_path / "api_token.txt").write_text("\n")
    monkeypatch.setenv("API_TOKEN_FILE", str(tmp_path / "api_token.txt"))
    with pytest.raises(SystemExit, match="No token"):
        load_secure()


@pytest.fixture
def client(tmp_path, monkeypatch):
    save_model(PIPELINE, {"version": 7}, tmp_path / "churn.skops")
    monkeypatch.setenv("MODEL_FILE", str(tmp_path / "churn.skops"))
    monkeypatch.delenv("API_TOKEN_FILE", raising=False)
    monkeypatch.setenv("API_TOKEN", "s3cret")
    monkeypatch.setenv("REQUEST_LOG", str(tmp_path / "requests.jsonl"))
    with TestClient(load_secure().app) as client:
        yield client


def test_a_request_without_the_token_is_refused_before_the_body_is_read(client):
    assert client.post("/predict", json={**PERSON, "region": "africa"}).status_code == 401


def test_a_wrong_token_is_refused_and_the_right_one_is_not(client):
    assert client.post("/predict", json=PERSON, headers={"authorization": "Bearer nope"}).status_code == 401
    assert client.post("/predict", json=PERSON, headers={"authorization": "Bearer s3cret"}).status_code == 200


def test_health_needs_no_token(client):
    assert client.get("/health").status_code == 200
