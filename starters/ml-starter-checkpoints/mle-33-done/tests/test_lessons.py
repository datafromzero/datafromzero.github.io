"""The store of the lessons and the agent's checks, without the network, the encoder or the served model.

A fake encoder (words hashed into a vector) stands in for the real one, and a scripted `chat` stands in for the model, so these tests run in seconds and
in the plain `uv sync` of the first CI job. They hold the three rules of the capstone's ingestion (a changed lesson is the only one embedded again, a deleted
lesson leaves no chunk, a draft is never returned) and the rules of the loop (a budget stops it, a bad call is rejected, the call text is read once more).
"""

import hashlib
import io
import json

import numpy as np
import pytest

from ml_starter import lessons as lessons_module
from ml_starter.lessonagent import BUDGET, Budget, new_state, over, read_call, run_agent
from ml_starter.lessongolden import first_ok, paired_interval, right_calls, task_ok, where_ok
from ml_starter.lessons import DIM, LessonStore, docs_at, lesson_paths


class FakeEncoder:
    """Each word adds one hashed direction; the vector is normalized. The number of texts it has been asked to encode is kept."""

    def __init__(self):
        self.encoded = 0

    def encode(self, texts):
        out = []
        for text in texts:
            self.encoded += 1
            vector = np.zeros(DIM, dtype="float32")
            for word in text.lower().split():
                vector[int(hashlib.sha256(word.encode()).hexdigest(), 16) % DIM] += 1
            out.append(vector / (np.linalg.norm(vector) or 1))
        return np.array(out)


def lesson(lesson_id, title, status="published", prerequisites=(), body="Cats sleep in the sun and dogs run in the park all day long."):
    head = f"---\nid: {lesson_id}\ntitle: {title}\nstatus: {status}\nlevel: beginner\nduration: 30\nprerequisites: [{', '.join(prerequisites)}]\n---\n"
    return head + f"\n## The big idea\n\n{body}\n"


@pytest.fixture
def docs():
    return {
        ("sql", "basics"): lesson("sql-basics", "SQL basics", body="Select picks columns from a table and where keeps only the rows that match a condition."),
        ("sql", "joins"): lesson("sql-joins", "Joins", prerequisites=["sql-basics"], body="A join puts two tables side by side using a key that both tables share."),
        ("sql", "windows"): lesson("sql-windows", "Window functions", prerequisites=["sql-joins", "sql-secret"], body="A window function ranks rows inside each group without collapsing the group."),
        ("sql", "secret"): lesson("sql-secret", "A draft lesson", status="draft", body="Draft text about window functions and ranking rows inside each group is not public."),
    }


@pytest.fixture
def store(docs):
    store = LessonStore(":memory:")
    encoder = FakeEncoder()
    store.update(docs, encoder)
    store.encoder = encoder
    return store


def chunks_of_lesson(store, lesson_id):
    return store.db.execute("SELECT count(*) FROM chunks WHERE lesson_id = ?", [lesson_id]).fetchone()[0]


def test_a_draft_lesson_is_never_returned(store):
    assert chunks_of_lesson(store, "sql-secret") >= 1  # the draft was ingested, so the checks below can fail
    vector = store.encoder.encode(["window function ranks rows inside each group draft text"])[0]
    assert "sql-secret" not in {chunk["lesson_id"] for chunk in store.search(vector, k=10)}
    assert store.lesson("sql-secret") is None
    assert store.prerequisites("sql-secret") is None
    assert "sql-secret" not in {lesson_id for lesson_id, _ in store.all_lessons()}


def test_a_prerequisite_that_is_not_published_has_no_title(store):
    assert store.prerequisites("sql-windows") == [("sql-joins", "Joins"), ("sql-secret", None)]
    assert store.prerequisites("sql-basics") == []
    assert store.prerequisites("no-such-lesson") is None


def test_an_unchanged_store_embeds_nothing(store, docs):
    before = store.encoder.encoded
    report = store.update(docs, store.encoder)
    assert report == {"embedded": 0, "removed": 0, "lessons_removed": 0, "lessons_changed": 0}
    assert store.encoder.encoded == before


def test_only_the_changed_lesson_is_embedded_again(store, docs):
    before = store.encoder.encoded
    docs[("sql", "joins")] = lesson("sql-joins", "Joins", prerequisites=["sql-basics"], body="A join puts two tables side by side, and a left join keeps the rows with no match.")
    report = store.update(docs, store.encoder)
    assert report["lessons_changed"] == 1 and report["embedded"] == 1 and report["removed"] == 1
    assert store.encoder.encoded - before == 1
    vector = store.encoder.encode(["left join keeps the rows with no match"])[0]
    assert store.search(vector, k=1)[0]["lesson_id"] == "sql-joins"


def test_a_deleted_lesson_leaves_no_chunk(store, docs):
    del docs[("sql", "joins")]
    report = store.update(docs, store.encoder)
    assert report["lessons_removed"] == 1 and report["removed"] >= 1
    assert store.lesson("sql-joins") is None
    assert store.counts()[1] == store.db.execute("SELECT count(*) FROM chunks WHERE lesson_id != 'sql-joins'").fetchone()[0]
    vector = store.encoder.encode(["a join puts two tables side by side using a key"])[0]
    assert "sql-joins" not in {chunk["lesson_id"] for chunk in store.search(vector, k=10)}


def test_a_lesson_made_a_draft_is_no_longer_cited(store, docs):
    assert chunks_of_lesson(store, "sql-joins") >= 1
    docs[("sql", "joins")] = lesson("sql-joins", "Joins", status="draft", prerequisites=["sql-basics"], body="A join puts two tables side by side using a key that both tables share.")
    store.update(docs, store.encoder)
    assert chunks_of_lesson(store, "sql-joins") >= 1  # still ingested, now with the status draft
    vector = store.encoder.encode(["a join puts two tables side by side using a key"])[0]
    assert "sql-joins" not in {chunk["lesson_id"] for chunk in store.search(vector, k=10)}
    assert store.lesson("sql-joins") is None


class Reply(io.BytesIO):
    """What `urllib.request.urlopen` returns, enough for `with ... as reply: reply.read()`."""

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.close()


def fake_site(monkeypatch, tmp_path, commits):
    """A site whose commits are {ref: {path: file text}}: the file listing and the raw files are served from it, and every request is kept."""
    asked = []

    def urlopen(url, timeout):
        asked.append(url)
        if "/git/trees/" in url:
            ref = url.split("/git/trees/", 1)[1].split("?", 1)[0]
            tree = [{"path": path, "type": "blob"} for path in commits[ref]] + [{"path": "src/content/docs/sql", "type": "tree"}]
            return Reply(json.dumps({"truncated": False, "tree": tree}).encode())
        ref, path = url.split(lessons_module.RAW, 1)[1].split("/", 1)
        return Reply(commits[ref][path].encode())

    monkeypatch.setattr(lessons_module, "ROOT", tmp_path)
    monkeypatch.setattr(lessons_module.urllib.request, "urlopen", urlopen)
    return asked


def test_the_lessons_of_a_commit_are_the_files_that_commit_has(monkeypatch, tmp_path):
    base = {
        "src/content/docs/sql/joins.mdx": lesson("sql-joins", "Joins"),
        "src/content/docs/excel/xlookup.mdx": lesson("excel-xlookup", "XLOOKUP"),
        "src/content/docs/core/trust.mdx": lesson("core-trust", "Trust"),  # another stage
        "src/content/docs/sql/notes.md": "not a lesson",
        "notebooks/python/x.mdx": "not a lesson",
    }
    later = {**base, "src/content/docs/python/charts-plotly.mdx": lesson("python-charts-plotly", "Plotly")}  # a lesson added after the first release
    asked = fake_site(monkeypatch, tmp_path, {"v1": base, "abc1234": later})
    assert lesson_paths("v1") == [("excel", "xlookup"), ("sql", "joins")]
    assert lesson_paths("abc1234") == [("excel", "xlookup"), ("python", "charts-plotly"), ("sql", "joins")]
    before = len(asked)
    assert lesson_paths("abc1234")[0] == ("excel", "xlookup") and len(asked) == before  # the listing is kept, so it is asked for once
    assert set(docs_at("abc1234")) == set(lesson_paths("abc1234"))


def test_a_lesson_deleted_from_a_commit_is_dropped_by_the_update(monkeypatch, tmp_path):
    files = {f"src/content/docs/{area}/{slug}.mdx": lesson(f"{area}-{slug}", slug.title(), body=f"The {slug} lesson explains how {slug} works, with one worked example for each idea.")
             for area, slug in [("sql", "joins"), ("sql", "basics"), ("excel", "xlookup")]}
    fake_site(monkeypatch, tmp_path, {"old": files, "new": {path: text for path, text in files.items() if not path.endswith("joins.mdx")}})
    store = LessonStore(":memory:")
    encoder = FakeEncoder()
    store.update(docs_at("old"), encoder)
    assert chunks_of_lesson(store, "sql-joins") >= 1
    report = store.update(docs_at("new"), encoder)  # the deleted file is not in the new listing, so nothing asks for it
    assert report["lessons_removed"] == 1 and chunks_of_lesson(store, "sql-joins") == 0 and store.lesson("sql-joins") is None


def test_a_cut_short_listing_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(lessons_module, "ROOT", tmp_path)
    monkeypatch.setattr(lessons_module.urllib.request, "urlopen", lambda url, timeout: Reply(b'{"truncated": true, "tree": []}'))
    with pytest.raises(RuntimeError, match="cut short"):
        lesson_paths("v1")


def test_the_store_opened_by_the_server_cannot_be_written(tmp_path, docs):
    path = tmp_path / "lessons.duckdb"
    writer = LessonStore(path)
    writer.update(docs, FakeEncoder())
    writer.db.close()
    reader = LessonStore(path, read_only=True)
    assert reader.counts()[2] == 3
    with pytest.raises(Exception, match="read-only"):
        reader.db.execute("DELETE FROM lessons")
    with pytest.raises(Exception, match="read-only"):
        reader.db.execute("UPDATE lessons SET status = 'published'")


def test_a_link_carries_the_anchor_of_its_section(store):
    vector = store.encoder.encode(["select picks columns from a table"])[0]
    assert store.search(vector, k=1)[0]["url"].endswith("/sql/basics/#the-big-idea")


# The golden tasks: the graders say yes and no where they should.
def test_task_is_scored_on_both_halves(store):
    item = ("window functions", "sql-windows")
    right = "Window functions are taught in the lesson Window functions. Learn first: Joins and sql-secret."
    assert task_ok(item, right, store)
    assert where_ok(item, "Window functions. Learn first: Joins.", store) and not first_ok(item, "Window functions. Learn first: Joins.", store)  # a prerequisite with no title is named by its id
    assert task_ok(("joins", "sql-joins"), "It is in Joins. Learn first: SQL basics.", store)
    assert not task_ok(("joins", "sql-joins"), "It is in Joins.", store)
    assert not task_ok(("joins", "sql-joins"), "It is in Window functions. Learn first: SQL basics.", store)


def test_a_topic_with_no_lesson_is_refused_and_names_none(store):
    item = ("tape drives", None)
    assert task_ok(item, "No lesson teaches tape drives.", store)
    assert not task_ok(item, "Tape drives are taught in Joins.", store)
    assert not task_ok(item, "No lesson teaches tape drives, but see Joins.", store)


def test_the_trajectory_is_strict(store):
    search = ("search_lessons", {"query": "joins"})
    looked = ("prerequisites", {"lesson_id": "sql-joins"})
    assert right_calls(("joins", "sql-joins"), [search, looked], store)
    assert not right_calls(("joins", "sql-joins"), [looked], store)  # the search came second or never
    assert not right_calls(("joins", "sql-joins"), [search], store)  # the prerequisites were never looked up
    assert not right_calls(("joins", "sql-joins"), [search, ("prerequisites", {"lesson_id": "sql-basics"})], store)  # another lesson's prerequisites
    assert not right_calls(("joins", "sql-joins"), [search, looked, looked], store)  # a call that ran twice
    assert right_calls(("tape drives", None), [search], store)
    assert not right_calls(("tape drives", None), [search, looked], store)


def test_paired_interval_of_equal_systems_is_zero():
    same = [1, 0, 1, 1, 0, 0, 1, 0]
    assert paired_interval(same, same) == (0.0, 0.0, 0.0)
    difference, low, high = paired_interval([1] * 8, [0] * 8)
    assert difference == 8.0 and low == 8.0 and high == 8.0


# The loop: a scripted model, two fake tools.
CALL = '<tool_call>\n{"name": "search_lessons", "arguments": {"query": "joins"}}\n</tool_call>'


def script(*replies):
    """A `chat` that answers with the replies in order and counts as the server would (10 prompt tokens, 5 written)."""
    queue = list(replies)

    def chat(messages, tools=None, max_new_tokens=120):
        return {"text": queue.pop(0), "prompt_tokens": 10, "completion_tokens": 5, "seconds": 0.01}

    return chat


def act(name, arguments):
    return f"result of {name}"


def test_read_call_reads_arguments_written_as_text():
    assert read_call('{"name": "prerequisites", "arguments": "{\\"lesson_id\\": \\"sql-ctes\\"}"}').lesson_id == "sql-ctes"
    assert read_call('{"name": "search_lessons", "arguments": {"query": "joins"}}').query == "joins"


def test_a_call_that_does_not_check_is_rejected_and_not_run():
    ran = []
    bad = '<tool_call>\n{"name": "delete_everything", "arguments": {}}\n</tool_call>'
    state = run_agent("q", script(bad, "Done."), [], lambda name, arguments: ran.append(name) or "x")
    assert state["rejected"] == 1 and ran == [] and state["answer"] == "Done."


def test_a_reply_with_no_call_is_the_answer():
    state = run_agent("q", script(CALL, "The answer."), [], act)
    assert state["calls"] == [("search_lessons", {"query": "joins"})] and state["answer"] == "The answer." and state["stopped"] == "finished"
    assert state["steps"] == 2 and state["tokens_in"] == 20 and state["tokens_out"] == 10


@pytest.mark.parametrize("budget, why", [
    ({"max_steps": 2, "max_tokens": 10_000, "max_seconds": 60.0}, "max_steps"),
    ({"max_steps": 9, "max_tokens": 30, "max_seconds": 60.0}, "max_tokens"),
    ({"max_steps": 9, "max_tokens": 10_000, "max_seconds": 0.0}, "max_seconds"),
])
def test_a_budget_stops_a_loop_that_would_not_end(budget: Budget, why):
    state = run_agent("q", script(*[CALL] * 20), [], act, budget=budget)
    assert state["stopped"] == why and state["answer"] == ""


def test_over_names_the_first_budget_used_up():
    state = new_state("q")
    assert over(state, BUDGET) == ""
    state["steps"] = BUDGET["max_steps"]
    assert over(state, BUDGET) == "max_steps"
