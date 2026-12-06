"""The lessons of the site as a store: chunks that keep the facts a citation needs, in DuckDB, searched with a status filter and updated by content hash.

    uv run --group llm --group agent python -m ml_starter.lessons build v1.0.0     read the 88 lessons of that release, embed them, write data/lessons.duckdb
    uv run --group llm --group agent python -m ml_starter.lessons update 804eae5   bring the store to another commit, re-embedding only what changed

The ingestion is the one of lesson MLE30 (a chunk keeps its lesson, title, status, link with the anchor of its section, and a hash of its text), with one
table of lessons beside the chunks so that a tool can read a lesson's front matter and its prerequisites. Search is an exact scan of the chunks with
DuckDB's `array_cosine_similarity` (no index and no extension: at about 1,150 chunks a scan is enough). Only a lesson whose status is `published` is ever
returned by `search`, `front_matter` or `prerequisites`: a draft or a deleted lesson cannot be cited.
"""

import hashlib
import os
import re
import sys
import urllib.request

import duckdb
import yaml

from ml_starter.answerer import EMB_NAME, EMB_REVISION, paragraphs
from ml_starter.config import ROOT

RAW = "https://raw.githubusercontent.com/datafromzero/datafromzero.github.io/"
SITE = "https://datafromzero.github.io"
STORE = ROOT / "data" / "lessons.duckdb"
DIM = 384  # numbers in one vector of all-MiniLM-L6-v2
THRESHOLD = float(os.environ.get("LESSON_THRESHOLD", 0.40))  # the cosine under which a search says nothing matches (the refusal threshold of lesson MLE9); the variable is for the CI demo that plants a regression
SQL8 = ["null-handling", "group-by-having", "inner-join", "left-join-anti-join", "window-functions", "ctes", "dates-and-time", "case-expressions"]
OTHERS = {
    "sql": ["access-and-injection", "aggregate-functions", "ai-assisted-queries", "cohort-retention", "conditional-aggregation", "create-table-constraints", "deduplicate-latest-record",
            "designing-tables-workflow", "expressions-and-types", "from-spreadsheet-to-sql", "funnels", "indexes-and-explain", "join-fanout", "lag-lead-moving-windows", "modify-data-transactions",
            "normalization", "query-execution-order", "rank-top-n", "reading-er-diagrams", "recursive-ctes-date-spine", "relational-model", "scaling-and-nosql", "select-sort-limit",
            "self-and-multi-table-joins", "set-operations", "star-schema", "subqueries", "text-functions", "triggers-and-procedures", "views", "where-filtering"],
    "excel": ["ai-draft-and-verify", "cell-references", "charts-that-tell-the-truth", "cleaning-workflow", "conditional-totals", "date-functions", "dynamic-arrays", "first-formulas",
              "formula-errors-and-auditing", "grid-and-tidy-layout", "if-logic", "legacy-lookups", "numbers-dates-text-types", "one-screen-report", "pivot-grouping-and-share", "pivottables-build",
              "power-query-basics", "rules-and-validation", "sheets-query-bridge", "tables-sort-filter", "text-functions", "xlookup"],
    "python": ["ai-assisted-code", "apis-and-web-data", "cafe-quarterly-pack", "charts-matplotlib", "charts-seaborn", "conditionals", "dataframe-first-look", "dicts-and-sets", "environments-and-pip",
               "errors-and-debugging", "files-and-tables", "first-notebook", "functions-and-modules", "lists-and-loops", "notebook-to-script", "numpy-vectorization", "pandas-dates-and-resample",
               "pandas-derived-columns", "pandas-groupby-aggregate", "pandas-merge-and-validate", "pandas-missing-data-and-types", "pandas-reshape-wide-long", "pandas-select-and-filter",
               "pandas-text-cleaning", "pandas-transform-rank-rolling", "strings", "values-and-types"],
}
LESSONS = [("sql", slug) for slug in SQL8] + [(area, slug) for area, slugs in OTHERS.items() for slug in slugs]  # 88 lessons


def anchor(heading):
    """The link anchor of a heading as the site writes it: lowercase, characters other than letters, digits, underscores, spaces and hyphens dropped, each space a hyphen."""
    return re.sub(r" ", "-", re.sub(r"[^\w\s-]", "", heading.lower()))


def front_matter(raw):
    """The YAML header of a lesson as a dictionary: id, title, level, duration, status and the list of prerequisite ids."""
    head = re.match(r"---\n(.*?)\n---\n", raw, re.S).group(1)
    data = yaml.safe_load(head)
    return {"id": data["id"], "title": data["title"], "level": data.get("level", ""), "duration": int(data.get("duration", 0)),
            "status": data.get("status", "draft"), "prerequisites": list(data.get("prerequisites") or [])}


def chunks_of(paras, target=120):
    """Join the paragraphs of one lesson into chunks of about `target` words that never cross a section: (section, text)."""
    out, current, words, head = [], [], 0, ""
    for section, text in paras:
        size = len(text.split())
        if current and (words + size > target or section != head):
            out.append((head, " ".join(current)))
            current, words = [], 0
        if not current:
            head = section
        current.append(text)
        words += size
    if current:
        out.append((head, " ".join(current)))
    return out


def read_remote(ref, area, slug):
    """The raw text of one lesson at a release tag or a commit of the site's repository, kept in corpus/ so that it is downloaded once."""
    path = ROOT / "corpus" / ref / area / f"{slug}.mdx"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f"{RAW}{ref}/src/content/docs/{area}/{slug}.mdx", timeout=60) as reply:
            path.write_bytes(reply.read())
    return path.read_text(encoding="utf-8")


def docs_at(ref):
    """The 88 lessons at one version as {(area, slug): raw text}."""
    return {(area, slug): read_remote(ref, area, slug) for area, slug in LESSONS}


def lesson_rows(docs):
    """One row for each lesson: its front matter, its link, and the hash of its whole file."""
    rows = {}
    for (area, slug), raw in docs.items():
        meta = front_matter(raw)
        rows[meta["id"]] = {**meta, "stage": area, "slug": slug, "url": f"{SITE}/{area}/{slug}/", "file_hash": hashlib.sha256(raw.encode()).hexdigest()[:12]}
    return rows


def chunk_rows(docs):
    """Every chunk of every lesson: lesson id, section, link with the anchor, text and the hash of the text. A text that repeats inside one lesson is kept once."""
    rows = []
    for (area, slug), raw in docs.items():
        lesson, seen = front_matter(raw)["id"], set()
        for section, text in chunks_of(paragraphs(raw)):
            digest = hashlib.sha256(text.encode()).hexdigest()[:12]
            if digest not in seen:
                seen.add(digest)
                rows.append({"lesson_id": lesson, "section": section, "url": f"{SITE}/{area}/{slug}/" + (f"#{anchor(section)}" if section else ""), "text": text, "hash": digest})
    return rows


class Embedder:
    """The encoder of lessons MLE7 to MLE9 behind one method, loaded when it is first needed."""

    def __init__(self):
        self.model = None

    def encode(self, texts):
        if self.model is None:
            from sentence_transformers import SentenceTransformer

            self.model = SentenceTransformer(EMB_NAME, revision=EMB_REVISION, device="cpu")
        return self.model.encode(list(texts), batch_size=64).astype("float32")


class LessonStore:
    """Two tables in one DuckDB file: lessons (front matter, one row each) and chunks (text, link, hash and vector)."""

    def __init__(self, path=STORE, read_only=False):
        if str(path) != ":memory:" and not read_only:
            path.parent.mkdir(parents=True, exist_ok=True)
        self.db = duckdb.connect(str(path), read_only=read_only)
        if not read_only:
            self.db.execute("CREATE TABLE IF NOT EXISTS lessons (id VARCHAR PRIMARY KEY, title VARCHAR, stage VARCHAR, slug VARCHAR, level VARCHAR, duration INTEGER, status VARCHAR, "
                            "prerequisites VARCHAR[], url VARCHAR, file_hash VARCHAR)")
            self.db.execute(f"CREATE TABLE IF NOT EXISTS chunks (lesson_id VARCHAR, section VARCHAR, url VARCHAR, text VARCHAR, hash VARCHAR, embedding FLOAT[{DIM}])")

    def update(self, docs, embedder):
        """Bring the store to `docs` and return what changed: chunks embedded now, chunks removed, lessons removed and lessons whose file changed.
        A lesson whose file hash is unchanged is skipped; a chunk whose text hash is already stored is kept with its vector; a lesson that is no longer in
        `docs` loses its row and its chunks."""
        lessons, chunks = lesson_rows(docs), chunk_rows(docs)
        stored = dict(self.db.execute("SELECT id, file_hash FROM lessons").fetchall())
        gone = [lesson for lesson in stored if lesson not in lessons]
        removed = 0
        for lesson in gone:
            removed += self.db.execute("DELETE FROM chunks WHERE lesson_id = ?", [lesson]).fetchone()[0]
            self.db.execute("DELETE FROM lessons WHERE id = ?", [lesson])
        changed = {lesson for lesson, row in lessons.items() if stored.get(lesson) != row["file_hash"]}
        embedded = 0
        for lesson in changed:
            wanted = [chunk for chunk in chunks if chunk["lesson_id"] == lesson]
            have = {hash_ for (hash_,) in self.db.execute("SELECT hash FROM chunks WHERE lesson_id = ?", [lesson]).fetchall()}
            keep = {chunk["hash"] for chunk in wanted}
            for hash_ in have - keep:
                removed += self.db.execute("DELETE FROM chunks WHERE lesson_id = ? AND hash = ?", [lesson, hash_]).fetchone()[0]
            fresh = [chunk for chunk in wanted if chunk["hash"] not in have]
            if fresh:
                vectors = embedder.encode([chunk["text"] for chunk in fresh])
                self.db.executemany(f"INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?::FLOAT[{DIM}])",
                                    [[c["lesson_id"], c["section"], c["url"], c["text"], c["hash"], v.tolist()] for c, v in zip(fresh, vectors)])
                embedded += len(fresh)
            row = lessons[lesson]
            self.db.execute("DELETE FROM lessons WHERE id = ?", [lesson])
            self.db.execute("INSERT INTO lessons VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [row["id"], row["title"], row["stage"], row["slug"], row["level"], row["duration"],
                                                                                          row["status"], row["prerequisites"], row["url"], row["file_hash"]])
        return {"embedded": embedded, "removed": removed, "lessons_removed": len(gone), "lessons_changed": len(changed)}

    def counts(self):
        """(lessons, chunks, published lessons)."""
        return (self.db.execute("SELECT count(*) FROM lessons").fetchone()[0], self.db.execute("SELECT count(*) FROM chunks").fetchone()[0],
                self.db.execute("SELECT count(*) FROM lessons WHERE status = 'published'").fetchone()[0])

    def search(self, vector, k=3):
        """The k published chunks most similar to the vector, as dictionaries with the score. The status filter is part of the query: it cannot be forgotten by a caller."""
        rows = self.db.execute(
            f"SELECT c.lesson_id, l.title, c.section, c.url, c.text, array_cosine_similarity(c.embedding, ?::FLOAT[{DIM}]) AS score "
            "FROM chunks c JOIN lessons l ON l.id = c.lesson_id WHERE l.status = 'published' ORDER BY score DESC LIMIT ?", [vector.tolist(), k]).fetchall()
        return [{"lesson_id": a, "title": b, "section": c, "url": d, "text": e, "score": round(float(f), 3)} for a, b, c, d, e, f in rows]

    def all_lessons(self):
        """Every published lesson as (id, title) pairs."""
        return self.db.execute("SELECT id, title FROM lessons WHERE status = 'published' ORDER BY id").fetchall()

    def lesson(self, lesson_id):
        """The row of one published lesson as a dictionary, or None when there is no such lesson or it is not published."""
        row = self.db.execute("SELECT id, title, stage, level, duration, status, prerequisites, url FROM lessons WHERE id = ? AND status = 'published'", [lesson_id]).fetchone()
        return None if row is None else dict(zip(["id", "title", "stage", "level", "duration", "status", "prerequisites", "url"], row))

    def prerequisites(self, lesson_id):
        """The prerequisites of a published lesson as (id, title) pairs, in the order the lesson lists them; the title is None for one that is not in the store as published."""
        row = self.lesson(lesson_id)
        if row is None:
            return None
        found = []
        for needed in row["prerequisites"]:
            title = self.db.execute("SELECT title FROM lessons WHERE id = ? AND status = 'published'", [needed]).fetchone()
            found.append((needed, title[0] if title else None))
        return found


def main():
    command, ref = (sys.argv + ["", ""])[1:3]
    if command not in ("build", "update") or not ref:
        sys.exit(__doc__)
    store = LessonStore()
    changed = store.update(docs_at(ref), Embedder())
    print(f"{command} to {ref}: {changed}; the store holds {store.counts()} (lessons, chunks, published lessons)")


if __name__ == "__main__":
    main()
