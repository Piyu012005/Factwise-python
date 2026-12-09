
from django.db import IntegrityError, transaction

from team_base import TeamBase
from planner.models import User, Team

from planner.validators import (
    parse_request,
    validate_string,
    validate_user_ids,
    get_object,
    json_response,
    format_datetime,
)

class TeamAPI(TeamBase):
    """Concrete implementation of team management APIs."""

    @staticmethod
    def _serialize_team(team):
        """Convert a team object into the required response format."""

        return {
            "name": team.name,
            "description": team.description,
            "creation_time": format_datetime(
                team.creation_time
            ),
            "admin": str(team.admin_id)
        }

    @staticmethod
    def _get_users(data):
        """Validate and retrieve all requested users."""

        user_ids = validate_user_ids(data)

        users = User.objects.in_bulk(user_ids)

        if len(users) != len(user_ids):
            raise ValueError(
                "One or more users do not exist."
            )

        return list(users.values())

    def create_team(self, request: str) -> str:
        """Create a new team."""

        data = parse_request(request)

        name = validate_string(data, "name", 64)

        description = validate_string(
            data, "description", 128,
            allow_empty=True
        )

        admin = get_object(
            User, data.get("admin"), "admin"
        )

        if Team.objects.filter(name=name).exists():
            raise ValueError("Team name already exists.")

        try:
            with transaction.atomic():

                team = Team.objects.create(
                    name=name,
                    description=description,
                    admin=admin
                )

                # The administrator is also a team member.
                team.members.add(admin)

        except IntegrityError as exc:
            raise ValueError(
                "Unable to create team."
            ) from exc

        return json_response({
            "id": str(team.id)
        })

    def list_teams(self) -> str:
        """Return all teams."""

        teams = Team.objects.order_by(
            "creation_time", "id"
        )

        return json_response([
            self._serialize_team(team)
            for team in teams
        ])

    def describe_team(self, request: str) -> str:
        """Return details of a specific team."""

        data = parse_request(request)

        team = get_object(
            Team, data.get("id")
        )

        return json_response(
            self._serialize_team(team)
        )

    def update_team(self, request: str) -> str:
        """Update team name, description and administrator."""

        data = parse_request(request)

        team_data = data.get("team")

        if not isinstance(team_data, dict):
            raise ValueError(
                "The team field must contain a JSON object."
            )

        name = validate_string(
            team_data, "name", 64
        )

        description = validate_string(
            team_data, "description", 128,
            allow_empty=True
        )

        admin = get_object(
            User, team_data.get("admin"), "admin"
        )

        try:
            with transaction.atomic():

                team = get_object(
                    Team, data.get("id")
                )

                if Team.objects.filter(
                    name=name
                ).exclude(pk=team.pk).exists():

                    raise ValueError(
                        "Team name already exists."
                    )

                team.name = name
                team.description = description
                team.admin = admin

                team.save(update_fields=[
                    "name",
                    "description",
                    "admin"
                ])

                # Ensure the new admin is a team member.
                team.members.add(admin)

        except IntegrityError as exc:
            raise ValueError(
                "Unable to update team."
            ) from exc

        return json_response({})

    def add_users_to_team(self, request: str):
        """Add up to 50 users to a team."""

        data = parse_request(request)

        with transaction.atomic():

            team = get_object(
                Team, data.get("id")
            )

            users = self._get_users(data)

            team.members.add(*users)

        return json_response({})

    def remove_users_from_team(self, request: str):
        """Remove up to 50 users from a team."""

        data = parse_request(request)

        with transaction.atomic():

            team = get_object(
                Team, data.get("id")
            )

            users = self._get_users(data)

            if any(
                user.id == team.admin_id
                for user in users
            ):
                raise ValueError(
                    "The team administrator cannot be removed."
                )

            team.members.remove(*users)

        return json_response({})

    def list_team_users(self, request: str):
        """Return all members of a team."""

        data = parse_request(request)

        team = get_object(
            Team, data.get("id")
        )

        users = team.members.order_by(
            "creation_time", "id"
        )

        result = [
            {
                "id": str(user.id),
                "name": user.name,
                "display_name": user.display_name
            }
            for user in users
        ]

        return json_response(result)