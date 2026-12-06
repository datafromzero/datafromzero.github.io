"""The churn service behind a bearer token. The token comes from the environment, and the service will not start without it.

    API_TOKEN=... uv run uvicorn ml_starter.secure:app --port 8000

`/health` stays open, so a host can ask whether the service is ready without holding the secret. Every other path needs the header
`Authorization: Bearer <the token>`; a request without it is answered before the body is read, so before the contract or the model.
"""

import hmac
import os
import sys

from starlette.responses import JSONResponse

from ml_starter.serve import app as inner


def read_token():
    """The secret from the environment variable API_TOKEN. Missing or empty: stop at once, with a message, and never fall back to a default."""
    token = os.environ.get("API_TOKEN", "")
    if not token:
        sys.exit("API_TOKEN is not set, so the service will not start. Set it in the environment (see .env.example), not in the code or the image.")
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
