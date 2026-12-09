
from django.db import IntegrityError, transaction

from user_base import UserBase
from planner.models import User

from planner.validators import (
    parse_request,
    validate_string,
    get_object,
    json_response,
    format_datetime,
)

class UserAPI(UserBase):
    """Concrete implementation of the user management APIs."""

    def create_user(self, request: str) -> str:
        """Create a new user and return the generated ID."""

        data = parse_request(request)

        name = validate_string(data, "name", 64)

        display_name = validate_string(
            data, "display_name", 64
        )

        if User.objects.filter(name=name).exists():
            raise ValueError("Username already exists.")

        try:
            with transaction.atomic():
                user = User.objects.create(
                    name=name,
                    display_name=display_name
                )
        except IntegrityError as exc:
            raise ValueError(
                "Unable to create user. Username may already exist."
            ) from exc

        return json_response({
            "id": str(user.id)
        })

    def list_users(self) -> str:
        """Return all registered users."""

        users = User.objects.order_by(
            "creation_time", "id"
        )

        result = [
            {
                "name": user.name,
                "display_name": user.display_name,
                "creation_time": format_datetime(
                    user.creation_time
                )
            }
            for user in users
        ]

        return json_response(result)

    def describe_user(self, request: str) -> str:
        """Return details of a specific user."""

        data = parse_request(request)

        user = get_object(User, data.get("id"))

        return json_response({
            "name": user.name,
            "description": user.display_name,
            "creation_time": format_datetime(
                user.creation_time
            )
        })

    def update_user(self, request: str) -> str:
        """Update a user's display name."""

        data = parse_request(request)

        user = get_object(User, data.get("id"))

        user_data = data.get("user")

        if not isinstance(user_data, dict):
            raise ValueError(
                "The user field must contain a JSON object."
            )

        name = validate_string(
            user_data, "name", 64
        )

        display_name = validate_string(
            user_data, "display_name", 128
        )

        if name != user.name:
            raise ValueError(
                "Username cannot be updated."
            )

        user.display_name = display_name

        user.save(update_fields=["display_name"])

        return json_response({})

    def get_user_teams(self, request: str) -> str:
        """Return all teams associated with a user."""

        data = parse_request(request)

        user = get_object(User, data.get("id"))

        teams = user.teams.order_by(
            "creation_time", "id"
        )

        result = [
            {
                "name": team.name,
                "description": team.description,
                "creation_time": format_datetime(
                    team.creation_time
                )
            }
            for team in teams
        ]

        return json_response(result)