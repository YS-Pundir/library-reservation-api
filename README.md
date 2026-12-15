# Library Book Reservation API (Scenario B)

A small API for reserving library books. It runs locally in Python, and the
same code is written to run in AWS Lambda behind API Gateway later.

## Endpoints

| Method | Path                | Success | Errors                                              |
|--------|---------------------|---------|-----------------------------------------------------|
| GET    | `/books`            | 200     | 405 wrong method                                    |
| POST   | `/reservations`     | 201     | 400 missing/invalid fields, 404 unknown book, 409 no copies left |
| GET    | `/reservations/{id}`| 200     | 404 unknown reservation                             |

Example request and response:

```
POST /reservations
{"bookId": "B101", "studentAlias": "S01"}

201
{"reservationId": "RS-1A2B3C4D", "bookId": "B101", "studentAlias": "S01",
 "createdAt": "2027-01-10T09:00:00+00:00", "status": "confirmed"}
```

## Setup

Requires Python 3.10 or newer.

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run the API locally

```
python server.py
```

Then, in another terminal:

```
curl http://localhost:8000/books
curl -X POST http://localhost:8000/reservations -H "Content-Type: application/json" \
     -d '{"bookId": "B101", "studentAlias": "S01"}'
curl http://localhost:8000/reservations/RS-XXXXXXXX
```

## Run the tests

```
python -m pytest -q
```

The tests cover the required success test (reserve B101, retrieve it, reject
B999), the 400 and 404 cases, the 409 case, persistence across restarts, the
Lambda event format, and routing errors.

## Project layout

```
api/
  app.py          routing + Lambda entry point (lambda_handler)
  handlers.py     business logic per endpoint
  validation.py   input checks
  store.py        storage (local JSON file for now)
data/
  sample_books.json   sample catalogue with invented books
server.py         local HTTP server (no AWS needed)
tests/test_api.py automated tests
```

## Sample data

All books and student aliases are invented. Do not add real student or staff data.

| bookId | Title              | Copies |
|--------|--------------------|--------|
| B101   | The Little Prince  | 2      |
| B102   | Clean Code         | 1      |
| B103   | Dune               | 3      |
| B104   | Python Crash Course| 0      |

Reservations are written to `data/reservations.json` (git-ignored).

## AWS mapping (for the report)

| Local part             | AWS service                    | Lab   |
|------------------------|--------------------------------|-------|
| `route()` / `server.py`| API Gateway (HTTP routes)      | 10    |
| `api/handlers.py`      | Lambda (`lambda_handler`)      | 09    |
| `FileStore`            | DynamoDB (`reservationId` key) | 07    |
| Least-privilege roles  | IAM                            | 04    |

## Known limitations

- Storage is a local JSON file, so it works for one process only. DynamoDB is needed for multi-user access.
- Reserving a copy is atomic only inside this process (a lock). In DynamoDB this needs a conditional write, otherwise two requests can reserve the last copy at once.
- No authentication: `studentAlias` is trusted as given.
- The API is not deployed. The AWS services above are designed and taught in the labs, not running.
