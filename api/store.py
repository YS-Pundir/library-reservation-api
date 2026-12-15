"""Persistent storage for books and reservations.

Local version: a JSON file on disk, guarded by a lock so that the
"check copies left, then save reservation" step is atomic.
In AWS (Week 4) this is replaced by DynamoDB with a conditional write.
"""
import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

ACTIVE_STATUS = "confirmed"


class BookNotFound(Exception):
    pass


class NoCopiesAvailable(Exception):
    pass


class FileStore:
    def __init__(self, books_path, reservations_path):
        self._books_path = Path(books_path)
        self._reservations_path = Path(reservations_path)
        self._lock = threading.Lock()
        books = json.loads(self._books_path.read_text(encoding="utf-8"))
        self._books = {book["bookId"]: book for book in books}
        self._reservations = {}
        if self._reservations_path.exists():
            records = json.loads(self._reservations_path.read_text(encoding="utf-8") or "[]")
            self._reservations = {r["reservationId"]: r for r in records}

    # ----- helpers (call only while holding the lock) -----
    def _active_count(self, book_id):
        return sum(
            1 for r in self._reservations.values()
            if r["bookId"] == book_id and r["status"] == ACTIVE_STATUS
        )

    def _available(self, book):
        return book["copies"] - self._active_count(book["bookId"])

    def _save(self):
        self._reservations_path.parent.mkdir(parents=True, exist_ok=True)
        records = list(self._reservations.values())
        self._reservations_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

    # ----- public API -----
    def list_books(self):
        with self._lock:
            return [
                {
                    "bookId": b["bookId"],
                    "title": b["title"],
                    "author": b["author"],
                    "available": self._available(b),
                }
                for b in self._books.values()
            ]

    def reserve(self, book_id, student_alias):
        with self._lock:
            book = self._books.get(book_id)
            if book is None:
                raise BookNotFound(book_id)
            if self._available(book) <= 0:
                raise NoCopiesAvailable(book_id)
            reservation_id = self._new_id()
            record = {
                "reservationId": reservation_id,
                "bookId": book_id,
                "studentAlias": student_alias,
                "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "status": ACTIVE_STATUS,
            }
            self._reservations[reservation_id] = record
            self._save()
            return dict(record)

    def get_reservation(self, reservation_id):
        with self._lock:
            record = self._reservations.get(reservation_id)
            return dict(record) if record else None

    def _new_id(self):
        while True:
            candidate = f"RS-{uuid.uuid4().hex[:8].upper()}"
            if candidate not in self._reservations:
                return candidate
