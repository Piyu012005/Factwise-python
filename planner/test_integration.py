
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase, override_settings
from django.utils import timezone

from user import UserAPI
from team import TeamAPI
from project_board import ProjectBoardAPI

from planner.models import User, Team, Board, Task

class PlannerIntegrationTests(TestCase):

    def setUp(self):

        self.users = UserAPI()
        self.teams = TeamAPI()
        self.boards = ProjectBoardAPI()

    def create_user(self, name):

        return json.loads(
            self.users.create_user(json.dumps({
                "name": name,
                "display_name": name.title()
            }))
        )["id"]

    def create_team(self, admin_id):

        return json.loads(
            self.teams.create_team(json.dumps({
                "name": "Integration Team",
                "description": "Integration Testing",
                "admin": admin_id
            }))
        )["id"]

    def create_board(self, team_id):

        return json.loads(
            self.boards.create_board(json.dumps({
                "name": "Integration Board",
                "description": "End-to-end testing",
                "team_id": team_id,
                "creation_time": timezone.now().isoformat()
            }))
        )["id"]

    def create_task(self, board_id, user_id, title):

        return json.loads(
            self.boards.add_task(json.dumps({
                "board_id": board_id,
                "title": title,
                "description": "Integration test task",
                "user_id": user_id,
                "creation_time": timezone.now().isoformat()
            }))
        )["id"]

    def test_complete_project_lifecycle(self):

        admin_id = self.create_user("admin")
        member_id = self.create_user("developer")

        team_id = self.create_team(admin_id)

        self.teams.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [member_id]
        }))

        board_id = self.create_board(team_id)

        task_id = self.create_task(
            board_id,
            member_id,
            "Develop Application"
        )

        with self.assertRaises(ValueError):

            self.boards.close_board(json.dumps({
                "id": board_id
            }))

        self.boards.update_task_status(json.dumps({
            "id": task_id,
            "status": "COMPLETE"
        }))

        self.boards.close_board(json.dumps({
            "id": board_id
        }))

        board = Board.objects.get(id=board_id)

        self.assertEqual(
            board.status,
            Board.Status.CLOSED
        )

        self.assertIsNotNone(board.end_time)

        open_boards = json.loads(
            self.boards.list_boards(json.dumps({
                "id": team_id
            }))
        )

        self.assertEqual(open_boards, [])

        with TemporaryDirectory() as directory:

            with override_settings(
                BASE_DIR=Path(directory)
            ):

                result = json.loads(
                    self.boards.export_board(json.dumps({
                        "id": board_id
                    }))
                )

                report = (
                    Path(directory)
                    / "out"
                    / result["out_file"]
                )

                self.assertTrue(report.exists())

                content = report.read_text(
                    encoding="utf-8"
                )

                self.assertIn("100.0%", content)
                self.assertIn("CLOSED", content)

    def test_data_available_across_api_instances(self):

        user_id = self.create_user("persistent_user")

        another_user_api = UserAPI()

        result = json.loads(
            another_user_api.describe_user(json.dumps({
                "id": user_id
            }))
        )

        self.assertEqual(
            result["name"],
            "persistent_user"
        )

    def test_membership_consistency(self):

        admin_id = self.create_user("admin")
        member_id = self.create_user("member")

        team_id = self.create_team(admin_id)

        self.teams.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [member_id]
        }))

        user_teams = json.loads(
            self.users.get_user_teams(json.dumps({
                "id": member_id
            }))
        )

        self.assertEqual(len(user_teams), 1)

        self.teams.remove_users_from_team(json.dumps({
            "id": team_id,
            "users": [member_id]
        }))

        user_teams = json.loads(
            self.users.get_user_teams(json.dumps({
                "id": member_id
            }))
        )

        self.assertEqual(user_teams, [])

        self.assertTrue(
            User.objects.filter(id=member_id).exists()
        )

    def test_invalid_assignment_preserves_database(self):

        admin_id = self.create_user("admin")
        outsider_id = self.create_user("outsider")

        team_id = self.create_team(admin_id)
        board_id = self.create_board(team_id)

        initial_count = Task.objects.count()

        with self.assertRaises(ValueError):

            self.create_task(
                board_id,
                outsider_id,
                "Invalid Assignment"
            )

        self.assertEqual(
            Task.objects.count(),
            initial_count
        )

    def test_user_update_visible_in_team(self):

        admin_id = self.create_user("admin")
        member_id = self.create_user("developer")

        team_id = self.create_team(admin_id)

        self.teams.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [member_id]
        }))

        self.users.update_user(json.dumps({
            "id": member_id,
            "user": {
                "name": "developer",
                "display_name": "Senior Developer"
            }
        }))

        members = json.loads(
            self.teams.list_team_users(json.dumps({
                "id": team_id
            }))
        )

        updated_member = next(
            member for member in members
            if member["id"] == member_id
        )

        self.assertEqual(
            updated_member["display_name"],
            "Senior Developer"
        )