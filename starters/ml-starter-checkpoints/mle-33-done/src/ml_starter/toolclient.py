"""One MCP session kept open for a whole run: the client of lesson MLE12b, without the new server for every call.

    with ToolClient() as tools:
        print(tools.specs())                                   the tools in the form the chat template of the model takes
        print(tools.call("prerequisites", {"lesson_id": "sql-ctes"}))

The session runs in a thread of its own with its own event loop, so a plain function (the agent loop) can call it. The server starts once, with the
text encoder loaded once, and every call after the first takes milliseconds.
"""

import asyncio
import os
import sys
import threading
from concurrent.futures import Future

from mcp import Client, StdioServerParameters


class ToolClient:
    def __init__(self, store=None):
        env = {**os.environ, "MLFLOW_DISABLE_AGENT_HINT": "1", "TOKENIZERS_PARALLELISM": "false"}
        if store:
            env["LESSON_STORE"] = str(store)
        self.params = StdioServerParameters(command=sys.executable, args=["-m", "ml_starter.lesson_mcp"], env=env)
        self.loop = self.jobs = None  # both are made inside the thread
        self.ready = Future()
        self.thread = threading.Thread(target=lambda: asyncio.run(self.main()), daemon=True)
        self.thread.start()
        self.ready.result(timeout=120)

    async def main(self):
        """Open the session, then run jobs from the queue until a None arrives."""
        self.loop = asyncio.get_running_loop()
        self.jobs = asyncio.Queue()
        try:
            async with Client(self.params) as client:
                self.ready.set_result(True)
                while (job := await self.jobs.get()) is not None:
                    work, future = job
                    try:
                        future.set_result(await work(client))
                    except Exception as problem:  # the caller gets the problem, the session stays open
                        future.set_exception(problem)
        except Exception as problem:
            if not self.ready.done():
                self.ready.set_exception(problem)

    def run(self, work):
        """Run `await work(client)` inside the session and return its result."""
        future = Future()
        self.loop.call_soon_threadsafe(lambda: self.jobs.put_nowait((work, future)))
        return future.result(timeout=120)

    def specs(self):
        """The tools the server lists, as [{"type": "function", "function": {name, description, parameters}}]."""
        listing = self.run(lambda client: client.list_tools())
        return [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.input_schema}} for t in listing.tools]

    def call(self, name, arguments):
        """Ask the server to run one tool; the text it returns, or "error: ..." when the server reports a failure."""
        result = self.run(lambda client: client.call_tool(name, arguments))
        text = "".join(part.text for part in result.content)
        return ("error: " + text) if result.is_error else text

    def close(self):
        self.loop.call_soon_threadsafe(lambda: self.jobs.put_nowait(None))
        self.thread.join(timeout=20)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
