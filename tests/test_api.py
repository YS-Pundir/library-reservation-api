"""Tests for the library reservation API. Run with: python -m pytest -q"""
import json
import shutil
from pathlib import Path

import pytest

from api.app import lambda_handler, route
from api.store import FileStore

SAMPLE_BOOKS = Path(__file__).resolve().parent.parent / "data" / "sample_books.json"


@pytest.fixture
def store(tmp_path):
    books = tmp_path / "books.json"
    shutil.copy(SAMPLE_BOOKS, books)
    return FileStore(books, tmp_path / "reservations.json")


def test_list_books_shows_availability(store):
    status, body = route(store, "GET", "/books")
    assert status == 200
    book = next(b for b in body["books"] if b["bookId"] == "B101")
    assert book["available"] == 2
    assert next(b for b in body["books"] if b["bookId"] == "B104")["available"] == 0


def test_t01_post_valid_reservation_returns_201_and_id(store):
    status, body = route(store, "POST", "/reservations", json.dumps({"bookId": "B101", "studentAlias": "S01"}))
    assert status == 201
    assert body["reservationId"].startswith("RS-")
    assert body["bookId"] == "B101"
    assert body["studentAlias"] == "S01"
    assert body["status"] == "confirmed"
    assert body["createdAt"]


def test_t02_get_existing_reservation_returns_200(store):
    _, created = route(store, "POST", "/reservations", json.dumps({"bookId": "B101", "studentAlias": "S01"}))
    status, body = route(store, "GET", f"/reservations/{created['reservationId']}")
    assert status == 200
    assert body == created


def test_t03_missing_bookid_returns_400(store):
    status, body = route(store, "POST", "/reservations", json.dumps({"studentAlias": "S01"}))
    assert status == 400
    assert body["missing"] == ["bookId"]


def test_missing_student_alias_returns_400(store):
    status, body = route(store, "POST", "/reservations", json.dumps({"bookId": "B101", "studentAlias": "  "}))
    assert status == 400
    assert body["missing"] == ["studentAlias"]


def test_t04_unknown_reservation_returns_404(store):
    status, body = route(store, "GET", "/reservations/RS-DOESNOTEXIST")
    assert status == 404
    assert "error" in body


def test_unknown_book_returns_404(store):
    status, body = route(store, "POST", "/reservations", json.dumps({"bookId": "B999", "studentAlias": "S01"}))
    assert status == 404
    assert "B999" in body["error"]


def test_book_with_no_copies_left_returns_409(store):
    route(store, "POST", "/reservations", json.dumps({"bookId": "B102", "studentAlias": "S01"}))
    status, body = route(store, "POST", "/reservations", json.dumps({"bookId": "B102", "studentAlias": "S02"}))
    assert status == 409
    _, books = route(store, "GET", "/books")
    assert next(b for b in books["books"] if b["bookId"] == "B102")["available"] == 0


def test_invalid_json_returns_400(store):
    status, _ = route(store, "POST", "/reservations", "{not json")
    assert status == 400


def test_body_must_be_an_object(store):
    status, _ = route(store, "POST", "/reservations", json.dumps(["B101"]))
    assert status == 400


def test_missing_body_returns_400(store):
    status, _ = route(store, "POST", "/reservations", None)
    assert status == 400


def test_reservations_survive_restart(tmp_path):
    books = tmp_path / "books.json"
    shutil.copy(SAMPLE_BOOKS, books)
    first = FileStore(books, tmp_path / "reservations.json")
    _, created = route(first, "POST", "/reservations", json.dumps({"bookId": "B103", "studentAlias": "S03"}))

    second = FileStore(books, tmp_path / "reservations.json")  # simulates a new session
    status, body = route(second, "GET", f"/reservations/{created['reservationId']}")
    assert status == 200
    assert body["bookId"] == "B103"


def test_unknown_route_returns_404(store):
    assert route(store, "GET", "/nothing")[0] == 404
    assert route(store, "GET", "/reservations/RS-1/extra")[0] == 404


def test_wrong_method_returns_405(store):
    assert route(store, "DELETE", "/books")[0] == 405
    assert route(store, "GET", "/reservations")[0] == 405


def test_lambda_handler_accepts_api_gateway_event(monkeypatch, tmp_path):
    import api.app as app
    books = tmp_path / "books.json"
    shutil.copy(SAMPLE_BOOKS, books)
    monkeypatch.setattr(app, "_store", FileStore(books, tmp_path / "reservations.json"))

    event = {"httpMethod": "POST", "path": "/reservations", "body": json.dumps({"bookId": "B101", "studentAlias": "S01"})}
    response = lambda_handler(event)
    assert response["statusCode"] == 201
    reservation_id = json.loads(response["body"])["reservationId"]

    get_event = {"httpMethod": "GET", "path": f"/reservations/{reservation_id}"}
    assert lambda_handler(get_event)["statusCode"] == 200
    assert lambda_handler({"httpMethod": "GET", "path": "/reservations/RS-NOPE"})["statusCode"] == 404
