"""Routing and the AWS Lambda entry point.

route() works the same locally (server.py) and in Lambda. lambda_handler()
accepts the event shape API Gateway sends to Lambda (proxy integration).
"""
import json
import logging
import os
from pathlib import Path

from api import handlers
from api.store import FileStore

logger = logging.getLogger("library-api")

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_BOOKS = BASE_DIR / "data" / "sample_books.json"
DEFAULT_RESERVATIONS = BASE_DIR / "data" / "reservations.json"

KNOWN_PATHS = {"/books": {"GET"}, "/reservations": {"POST"}}
RESERVATION_PREFIX = "/reservations/"

_store = None


def get_store():
    """Create the store once per process (Lambda reuses it between calls)."""
    global _store
    if _store is None:
        _store = FileStore(
            os.environ.get("BOOKS_PATH", DEFAULT_BOOKS),
            os.environ.get("RESERVATIONS_PATH", DEFAULT_RESERVATIONS),
        )
    return _store


def route(store, method, path, body=None):
    """Return (status_code, body_dict) for a request."""
    method = (method or "").upper()
    path = (path or "/").rstrip("/") or "/"

    if path.startswith(RESERVATION_PREFIX):
        reservation_id = path[len(RESERVATION_PREFIX):]
        if "/" in reservation_id:
            return 404, {"error": "Route not found"}
        if method != "GET":
            return 405, {"error": f"Method {method} not allowed"}
        return handlers.get_reservation(store, reservation_id)

    if path in KNOWN_PATHS:
        if method not in KNOWN_PATHS[path]:
            return 405, {"error": f"Method {method} not allowed"}
        if path == "/books":
            return handlers.list_books(store)
        return handlers.create_reservation(store, body)

    return 404, {"error": "Route not found"}


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def lambda_handler(event, context=None):
    """AWS Lambda entry point (API Gateway proxy integration)."""
    try:
        method = event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method")
        path = event.get("path") or event.get("rawPath") or "/"
        status, body = route(get_store(), method, path, event.get("body"))
        return _response(status, body)
    except Exception:  # never leak internals to the caller
        logger.exception("Unhandled error")
        return _response(500, {"error": "Internal server error"})
