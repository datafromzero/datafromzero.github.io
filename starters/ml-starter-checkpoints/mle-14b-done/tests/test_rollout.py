"""The router sends the same requests to the same prompt every time, and the service follows an alias the moment it moves."""

import pytest

from ml_starter import prompts
from ml_starter.rollout import PromptService, bucket, route, shadow


class FakeAnswerer:
    """Stands in for the model: its answer is the prompt it was given, so a test sees which prompt answered."""

    prompt = ""

    def answer(self, question):
        return {"answer": self.prompt, "question": question}


@pytest.fixture
def registry(tmp_path, monkeypatch):
    monkeypatch.setattr(prompts, "TRACKING_URI", f"sqlite:///{tmp_path / 'store.db'}")
    first = prompts.register("first prompt", "the first prompt")
    second = prompts.register("second prompt", "the second prompt")
    prompts.set_alias("champion", first)
    prompts.set_alias("candidate", second)
    return first, second


def test_a_request_always_lands_in_the_same_bucket():
    assert [bucket(i) for i in range(5)] == [bucket(i) for i in range(5)]
    assert all(0 <= bucket(i) < 100 for i in range(1000))


def test_the_share_decides_how_many_requests_go_to_the_candidate():
    assert {route(i, 0) for i in range(1000)} == {"champion"}
    assert {route(i, 100) for i in range(1000)} == {"candidate"}
    ten = sum(route(i, 10) == "candidate" for i in range(10_000))
    assert 900 <= ten <= 1100


def test_a_larger_share_keeps_every_request_the_smaller_share_had():
    small = {i for i in range(2000) if route(i, 5) == "candidate"}
    large = {i for i in range(2000) if route(i, 20) == "candidate"}
    assert small <= large


def test_the_service_answers_with_the_version_the_alias_names_now(registry):
    first, second = registry
    service = PromptService(FakeAnswerer(), share=0)
    assert service.ask(1, "q")["prompt_version"] == first
    prompts.set_alias("champion", second)  # the rollout is a move of the alias, with no restart
    answer = service.ask(1, "q")
    assert (answer["prompt_version"], answer["answer"]) == (second, "second prompt")


def test_the_shadow_answers_every_question_twice(registry):
    both = shadow(FakeAnswerer(), ["a", "b"])
    assert [row["champion"]["answer"] for row in both] == ["first prompt"] * 2
    assert [row["candidate"]["answer"] for row in both] == ["second prompt"] * 2
