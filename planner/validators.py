
import json
import uuid

from django.core.exceptions import ObjectDoesNotExist

def reject_json_constant(value):
    raise ValueError(
        f"Invalid JSON constant: {value}"
    )

def parse_request(request: str) -> dict:
    """Validate and parse a JSON object."""

    if not isinstance(request, str):
        raise ValueError(
            "Request must be a JSON string."
        )

    try:
        data = json.loads(
            request,
            parse_constant=reject_json_constant
        )

    except ValueError as exc:
        raise ValueError(
            "Invalid JSON request."
        ) from exc

    if not isinstance(data, dict):
        raise ValueError(
            "Request must contain a JSON object."
        )

    return data

def validate_string(data, field, max_length, allow_empty=False):
    """Validate a required string field."""

    if field not in data:
        raise ValueError(f"Missing required field: {field}")

    value = data[field]

    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string.")

    if not allow_empty and not value.strip():
        raise ValueError(f"{field} cannot be empty.")

    if len(value) > max_length:
        raise ValueError(
            f"{field} cannot exceed {max_length} characters."
        )

    return value

def validate_id(value, field="id"):
    """Validate and convert a string into a UUID."""

    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string.")

    try:
        return uuid.UUID(value)
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError(f"Invalid {field}.") from exc

def get_object(model_or_queryset, value, field="id"):
    """Retrieve an object using a validated UUID."""

    object_id = validate_id(value, field)

    if hasattr(model_or_queryset, "objects"):
        queryset = model_or_queryset.objects
        model_name = model_or_queryset.__name__
    else:
        queryset = model_or_queryset
        model_name = queryset.model.__name__

    try:
        return queryset.get(pk=object_id)

    except ObjectDoesNotExist as exc:
        raise ValueError(
            f"{model_name} not found."
        ) from exc

def json_response(data):
    """Convert Python data into a JSON response string."""

    return json.dumps(data, ensure_ascii=False)

def format_datetime(value):
    """Convert datetime into ISO 8601 format."""

    return value.isoformat() if value else None

def validate_user_ids(data, field="users", max_users=50):
    """Validate a list of user IDs."""

    if field not in data:
        raise ValueError(f"Missing required field: {field}")

    users = data[field]

    if not isinstance(users, list):
        raise ValueError(f"{field} must be a list.")

    if len(users) > max_users:
        raise ValueError(
            f"A maximum of {max_users} users is allowed per request."
        )

    user_ids = [
        validate_id(user_id, "user_id")
        for user_id in users
    ]

    if len(user_ids) != len(set(user_ids)):
        raise ValueError("Duplicate user IDs are not allowed.")

    return user_ids

def validate_datetime(data, field="creation_time"):
    """Validate an ISO 8601 datetime string."""

    from django.utils.dateparse import parse_datetime
    from django.utils import timezone
    from datetime import timezone as datetime_timezone

    value = validate_string(data, field, 64)

    try:
        parsed = parse_datetime(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(
            f"Invalid datetime for {field}."
        ) from exc

    if parsed is None:
        raise ValueError(
            f"{field} must be a valid ISO 8601 datetime."
        )

    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(
            parsed, datetime_timezone.utc
        )

    return parsed

def validate_choice(data, field, allowed_values):
    """Validate a field against allowed values."""

    value = data.get(field)

    if not isinstance(value, str) or value not in allowed_values:
        raise ValueError(
            f"{field} must be one of: "
            + ", ".join(allowed_values)
        )

    return value