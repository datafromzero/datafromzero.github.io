"""The three tools of the lesson assistant as an MCP server that a client starts as a subprocess (stdio, as in lesson MLE12b).

    uv run --group llm --group agent python -m ml_starter.lesson_mcp      waits for a client on its standard input; a person does not type to it

The server opens data/lessons.duckdb (or the file named by LESSON_STORE) read-only, so it can only read what `ml_starter.lessons` stored. It loads the text
encoder once, when it starts. A tool returns a line of text; a lesson that is not published, or does not exist, gets the same answer: "no such lesson".
"""

import os
from pathlib import Path

from mcp.server import MCPServer

from ml_starter.lessons import STORE, THRESHOLD, Embedder, LessonStore

mcp = MCPServer("lessons")
store = LessonStore(Path(os.environ.get("LESSON_STORE", STORE)), read_only=True)
embedder = Embedder()
embedder.encode(["warm up"])  # the first call loads the model, which takes seconds: do it before a client asks, not during the first question


def find(topic, limit=3):
    """The best lessons for a topic as dictionaries, best first, one for each lesson, or an empty list when even the best chunk is under the threshold."""
    chunks = store.search(embedder.encode([topic])[0], k=12)
    if not chunks or chunks[0]["score"] < THRESHOLD:
        return []
    seen, found = set(), []
    for chunk in chunks:
        if chunk["lesson_id"] not in seen:
            seen.add(chunk["lesson_id"])
            found.append(chunk)
    return found[:limit]


@mcp.tool()
def search_lessons(query: str) -> str:
    """Search the published lessons of the site for a topic. Returns up to three lessons, best first, as: lesson_id | title | link."""
    found = find(query)
    if not found:
        return "no lesson matches this topic"
    return "\n".join(f"{chunk['lesson_id']} | {chunk['title']} | {chunk['url']}" for chunk in found)


@mcp.tool()
def lesson_frontmatter(lesson_id: str) -> str:
    """The front matter of one published lesson: title, stage, level, minutes, status and the ids of its prerequisites. Give a lesson id such as sql-ctes."""
    row = store.lesson(lesson_id)
    if row is None:
        return "no such lesson"
    return (f"id: {row['id']} | title: {row['title']} | stage: {row['stage']} | level: {row['level']} | minutes: {row['duration']} | status: {row['status']} | "
            f"prerequisites: {', '.join(row['prerequisites']) or 'none'}")


@mcp.tool()
def prerequisites(lesson_id: str) -> str:
    """The lessons to learn before one published lesson, as lesson_id | title. Give the lesson id."""
    found = store.prerequisites(lesson_id)
    if found is None:
        return "no such lesson"
    if not found:
        return "none: this lesson has no prerequisite"
    return "\n".join(f"{needed} | {title or 'not published yet'}" for needed, title in found)


if __name__ == "__main__":
    mcp.run("stdio")
