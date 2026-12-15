# Step 3: Test results

Environment: local Python server (`python server.py`, http://localhost:8000), no AWS.
Data: `data/sample_books.json` (invented books). Aliases are invented (`S01`).

## Test table

| Test ID | Action / input | Expected result | Observed result | Pass/Fail |
|---|---|---|---|---|
| Automated | `python -m pytest -q` | All tests pass | `15 passed` | Pass |
| T01 | POST `/reservations` `{"bookId":"B101","studentAlias":"S01"}` | 201 + generated unique ID | 201, `reservationId: RS-CE1B3B97`, status `confirmed` | Pass |
| T02 | GET `/reservations/RS-CE1B3B97` | 200 + stored details | 200, same record as T01 | Pass |
| T03 | POST `/reservations` `{"studentAlias":"S01"}` (no bookId) | 400 with readable error | 400, `"Missing required field(s): bookId"`, `missing: ["bookId"]` | Pass |
| T04 | GET `/reservations/RS-NOPE` | 404 with error message | 404, `"Reservation RS-NOPE not found"` | Pass |
| T05 | Stop server, restart, GET `/reservations/RS-CE1B3B97` | 200, data persists | 200, same record after restart | Pass |
| Success test | Reserve B101, retrieve it, reserve B999 | 201, 200, then rejected | 201, 200, then 404 `"Book B999 does not exist"` | Pass |

Additional checks run:

| Check | Expected | Observed | Pass/Fail |
|---|---|---|---|
| Invalid JSON body | 400 | 400 (covered by pytest) | Pass |
| Book with no copies left | 409 | 409 (covered by pytest) | Pass |
| Unknown route / wrong method | 404 / 405 | 404 / 405 (covered by pytest) | Pass |

## Response time (10 repeated requests to GET /books)

- Test conditions: local machine, Python 3.13, single process, `curl` timing (`time_total`).
- Results: average 0.0007 s, min 0.0006 s, max 0.0009 s.
- Limitation: measured on localhost with no network latency and no AWS. Real API Gateway + Lambda + DynamoDB latency would be higher and must be measured separately.

## Notes

- Test results above were produced by running the commands in the project's sandbox. Re-run them on your own machine and replace "Observed" with your own output before submitting. The reservation IDs will differ.
- Reservation IDs and timestamps will change on every run.
