"""Business logic for each endpoint. Each handler returns (status_code, body_dict)."""
from api.store import BookNotFound, NoCopiesAvailable
from api.validation import ValidationError, parse_json_body, validate_reservation


def list_books(store):
    return 200, {"books": store.list_books()}


def create_reservation(store, raw_body):
    try:
        data = parse_json_body(raw_body)
        fields = validate_reservation(data)
    except ValidationError as err:
        return 400, {"error": err.message, **err.details}

    try:
        record = store.reserve(fields["bookId"], fields["studentAlias"])
    except BookNotFound:
        return 404, {"error": f"Book {fields['bookId']} does not exist"}
    except NoCopiesAvailable:
        return 409, {"error": f"No copies of book {fields['bookId']} are available"}

    return 201, record


def get_reservation(store, reservation_id):
    if not reservation_id:
        return 400, {"error": "Reservation ID is required"}
    record = store.get_reservation(reservation_id)
    if record is None:
        return 404, {"error": f"Reservation {reservation_id} not found"}
    return 200, record
