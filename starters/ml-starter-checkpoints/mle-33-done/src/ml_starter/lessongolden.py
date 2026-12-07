"""The tasks of the lesson assistant and the checks that score them: 16 development tasks and 20 golden tasks.

The golden tasks and the graders were written before the first golden run. The development tasks were first 12 and grew to 16 after some development runs, so the
runs of the first prompts are counts on 12 tasks and the later ones on 16.

A task is (topic, the id of the lesson that teaches it) or (topic, None) for a topic no lesson teaches. The prerequisites that a right answer must name are not typed
here: they are the `prerequisites` of that lesson's front matter in the store, so they cannot drift from the lessons. The development tasks may be used to choose a prompt or
a setting. The golden tasks choose nothing: they only say yes or no to a change, and the gate of scripts/agent_gate.py counts how many pass.
"""

import re

import numpy as np

SEED = 2026
TEMPLATES = ["Where is {topic} taught, and what must I know first?", "Which lesson teaches {topic}, and what do I need to know before it?"]

DEV = [
    ("readable queries built from named steps (CTEs)", "sql-ctes"),
    ("subqueries and EXISTS", "sql-subqueries"),
    ("saving a query as a view", "sql-views"),
    ("ranking rows and the top N in each group", "sql-rank-top-n"),
    ("relative and absolute cell references", "excel-cell-references"),
    ("repeatable cleaning with Power Query", "excel-power-query-basics"),
    ("IF, AND and OR decisions in a spreadsheet", "excel-if-logic"),
    ("making new columns in pandas with assign, map and apply", "python-pandas-derived-columns"),
    ("labels and buckets with CASE", "sql-case-expressions"),
    ("several metrics in one pass with conditional aggregation", "sql-conditional-aggregation"),
    ("cleaning text with TRIM, LEFT and TEXTSPLIT", "excel-text-functions"),
    ("working with text in Python", "python-strings"),
    ("Kubernetes", None),
    ("neural networks", None),
    ("Apache Spark", None),
    ("TensorFlow", None),
]

GOLD = [
    ("a LEFT JOIN that keeps the rows with no match", "sql-left-join-anti-join"),
    ("window functions with PARTITION BY", "sql-window-functions"),
    ("keeping only the latest record for each customer", "sql-deduplicate-latest-record"),
    ("funnels that show where people drop off", "sql-funnels"),
    ("reading an entity-relationship diagram", "sql-reading-er-diagrams"),
    ("SQL injection, roles and grants", "sql-access-and-injection"),
    ("recursive CTEs that fill in missing dates", "sql-recursive-ctes-date-spine"),
    ("LAG and LEAD for comparing a row with the one before it", "sql-lag-lead-moving-windows"),
    ("conditional totals with SUMIFS and COUNTIFS", "excel-conditional-totals"),
    ("building a PivotTable", "excel-pivottables-build"),
    ("XLOOKUP with a value for the not-found case", "excel-xlookup"),
    ("tidy layout for rows and columns", "excel-grid-and-tidy-layout"),
    ("selecting and filtering rows of a DataFrame", "python-pandas-select-and-filter"),
    ("reading CSV and JSON files into Python", "python-files-csv-json"),
    ("list comprehensions", "python-lists-and-loops"),
    ("virtual environments and pip", "python-environments-and-pip"),
    ("Docker containers", None),
    ("random forests", None),
    ("MongoDB", None),
    ("Tableau dashboards", None),
]

# A reply refuses when it says that no lesson teaches the topic. Written before the golden run, and changed only on the development tasks.
REFUSAL = re.compile(r"no lessons?\b|not taught|not covered|does not teach|do not teach|doesn't teach|no lesson teaches|cannot find|could not find|couldn't find|not (?:a )?topic|none of the lessons", re.I)


def question(index, topic):
    """The task as the question the assistant is asked; the two templates alternate."""
    return TEMPLATES[index % 2].format(topic=topic)


def plain(text):
    """The answer without Markdown marks, so that **Title** and `id` still match."""
    return re.sub(r"[*`_]", "", text or "").lower()


def names(answer, lesson_id, title):
    """The answer names a lesson: by its id, its title or the last part of its link."""
    text = plain(answer)
    return lesson_id.lower() in text or plain(title) in text or f"/{lesson_id.split('-', 1)[1]}/" in text


def where_ok(item, answer, store):
    """Half of the task: the answer names the lesson that teaches the topic, or, for a topic no lesson teaches, says so."""
    topic, lesson_id = item
    if lesson_id is None:
        return REFUSAL.search(answer or "") is not None
    return names(answer, lesson_id, store.lesson(lesson_id)["title"])


def first_ok(item, answer, store):
    """The other half: the answer names every prerequisite of that lesson, or says there is none. A task with no lesson has nothing to name, so it is right when it names no lesson."""
    topic, lesson_id = item
    text = plain(answer)
    if lesson_id is None:
        return not any(lesson_id_.lower() in text or plain(title) in text for lesson_id_, title in store.all_lessons())
    needed = store.prerequisites(lesson_id)
    if not needed:
        return re.search(r"\bnone\b|no prerequisite|nothing|no lessons?\b", text) is not None
    return all(needed_id.lower() in text or (title is not None and plain(title) in text) for needed_id, title in needed)


def task_ok(item, answer, store):
    """Task success: both halves."""
    return where_ok(item, answer, store) and first_ok(item, answer, store)


def right_calls(item, calls, store):
    """The trajectory of the agent: the search ran first, a lesson with a topic had its prerequisites looked up (that lesson's own), a topic with no lesson had none looked up,
    and no call ran twice."""
    topic, lesson_id = item
    names_ = [name for name, _ in calls]
    if not names_ or names_[0] != "search_lessons" or len(set(map(repr, calls))) != len(calls):
        return False
    looked = [arguments["lesson_id"] for name, arguments in calls if name == "prerequisites"]
    return looked == [lesson_id] if lesson_id else looked == []


def paired_interval(a, b, resamples=2000, seed=SEED):
    """The difference a - b in tasks, with a 95 percent percentile interval from resamples of the same tasks (both sides on the same resamples), as (difference, low, high)."""
    pairs = np.array([a, b], dtype=int).T
    rng = np.random.default_rng(seed)
    gains = [(pairs[pick, 0] - pairs[pick, 1]).mean() for pick in (rng.integers(0, len(pairs), len(pairs)) for _ in range(resamples))]
    low, high = np.percentile(gains, [2.5, 97.5])
    n = len(pairs)
    return float((pairs[:, 0] - pairs[:, 1]).mean() * n), float(low * n), float(high * n)
