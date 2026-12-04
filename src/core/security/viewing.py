"""Which requests only read, so a showcase project may answer them for anyone.

The security middleware marks each request; ``require_project`` lets a showcase project
through only for a marked one. Unmarked (the default) means a write, so a path the middleware
never saw can never read a showcase project it does not own.
"""

from contextvars import ContextVar

READ_METHODS = frozenset({"GET", "HEAD"})

# POST routes that compute an answer and store nothing: checks, previews and downloads.
READ_LIKE_POSTS = (
    "/api/v1/design/case/validate",
    "/api/v1/plant/flowsheet/validate",
    "/api/v1/reporting/design/preview",
    "/api/v1/reporting/design/export",
)

# Paths a guest may not read even with GET: other people's data and admin settings.
GUEST_CLOSED = (
    "/api/v1/identity/users",
    "/api/v1/workspace/mcp",
    "/api/v1/assistant/usage",
    "/api/v1/assistant/preferences",
)

reading: ContextVar[bool] = ContextVar("reading", default=False)


def is_reading(method: str, path: str) -> bool:
    """Return whether a request only reads."""
    if method in READ_METHODS:
        return True
    return method == "POST" and path.startswith(READ_LIKE_POSTS)


def guest_may(method: str, path: str, query: str) -> bool:
    """Return whether the read-only guest may make this request."""
    if not is_reading(method, path):
        return False
    if path.startswith(GUEST_CLOSED):
        return False
    # the shared knowledge base is the team's; a project's library is part of the project
    if path.startswith("/api/v1/workspace/rag") and "project=" not in query:
        return False
    return True
