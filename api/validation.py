"""Input validation for reservation requests."""
import json

REQUIRED_RESERVATION_FIELDS = ("bookId", "studentAlias")


class ValidationError(Exception):
    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


def parse_json_body(raw):
    """Turn a request body (string, dict or None) into a dict or raise ValidationError."""
    if raw is None or raw == "":
        raise ValidationError("Request body is required")
    if isinstance(raw, dict):
        return raw
    try:
        data = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        raise ValidationError("Request body must be valid JSON")
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a JSON object")
    return data


def validate_reservation(data):
    """Check required fields. Returns the cleaned values or raises ValidationError."""
    missing = [
        field for field in REQUIRED_RESERVATION_FIELDS
        if not (isinstance(data.get(field), str) and data[field].strip())
    ]
    if missing:
        raise ValidationError(
            f"Missing required field(s): {', '.join(missing)}",
            {"missing": missing},
        )
    return {field: data[field].strip() for field in REQUIRED_RESERVATION_FIELDS}
