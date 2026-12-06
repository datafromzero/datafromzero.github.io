"""The churn service behind a bearer token. The token comes from the environment or from a file, and the service will not start without it.

    API_TOKEN=... uv run uvicorn ml_starter.secure:app --port 8000
    API_TOKEN_FILE=secrets/api_token.txt uv run uvicorn ml_starter.secure:app --port 8000

`/health` stays open, so a host can ask whether the service is ready without holding the secret. Every other path needs the header
`Authorization: Bearer <the token>`; a request without it is answered before the body is read, so before the contract or the model.
A managed container service puts a secret in a file (`/run/secrets/...`) or in the environment; this reads either one.
"""

import hmac
import os
import sys
from pathlib import Path

from starlette.responses import JSONResponse

from ml_starter.serve import app as inner


def read_token():
    """The secret: the first line of the file API_TOKEN_FILE names, else the variable API_TOKEN. Missing or empty: stop at once, never use a default."""
    path = os.environ.get("API_TOKEN_FILE")
    token = Path(path).read_text().strip() if path else os.environ.get("API_TOKEN", "")
    if not token:
        sys.exit("No token: set API_TOKEN, or API_TOKEN_FILE to a file that holds it, so the service will not start. Not in the code, not in the image.")
    return token.encode()


class Guard:
    """Wraps another ASGI application: it answers 401 for a request without the right token, and passes everything else on."""

    def __init__(self, application, token):
        self.application = application
        self.expected = b"Bearer " + token

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] != "/health":
            sent = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(sent, self.expected):
                await JSONResponse({"detail": "missing or wrong token"}, status_code=401)(scope, receive, send)
                return
        await self.application(scope, receive, send)


app = Guard(inner, read_token())
