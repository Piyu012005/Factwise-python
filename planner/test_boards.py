
import json
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase, override_settings
from django.utils import timezone

from user import UserAPI
from team import TeamAPI
from project_board import ProjectBoardAPI

from planner.models import Board, Task

class ProjectBoardAPITestCase(TestCase):

    def setUp(self):

        self.user_api = UserAPI()
        self.team_api = TeamAPI()
        self.board_api = ProjectBoardAPI()

        self.admin_id = self.create_user("admin")
        self.member_id = self.create_user("developer")

        self.team_id = json.loads(
            self.team_api.create_team(json.dumps({
                "name": "Engineering Team",
                "description": "Software Development",
                "admin": self.admin_id
            }))
        )["id"]

        self.team_api.add_users_to_team(json.dumps({
            "id": self.team_id,
            "users": [self.member_id]
        }))

    def create_user(self, name):

        return json.loads(
            self.user_api.create_user(json.dumps({
                "name": name,
                "display_name": name.title()
            }))
        )["id"]

    def create_board(self, name="Website Development",
                     team_id=None, **overrides):

        data = {
            "name": name,
            "description": "Website Project",
            "team_id": team_id or self.team_id,
            "creation_time": timezone.now().isoformat()
        }

        data.update(overrides)

        return json.loads(
            self.board_api.create_board(
                json.dumps(data)
            )
        )["id"]

    def create_task(self, board_id, title="Develop API",
                    **overrides):

        data = {
            "board_id": board_id,
            "title": title,
            "description": "Develop backend API",
            "user_id": self.member_id,
            "creation_time": timezone.now().isoformat()
        }

        data.update(overrides)

        return json.loads(
            self.board_api.add_task(
                json.dumps(data)
            )
        )["id"]

    def update_status(self, task_id, status):

        return self.board_api.update_task_status(
            json.dumps({
                "id": task_id,
                "status": status
            })
        )

    def close_board(self, board_id):

        return self.board_api.close_board(
            json.dumps({"id": board_id})
        )

    def test_create_board(self):

        board_id = self.create_board()

        board = Board.objects.get(id=board_id)

        self.assertEqual(
            board.status, Board.Status.OPEN
        )

    def test_duplicate_board_name(self):

        self.create_board()

        with self.assertRaises(ValueError):
            self.create_board()

    def test_same_board_name_different_teams(self):

        self.create_board()

        another_team_id = json.loads(
            self.team_api.create_team(json.dumps({
                "name": "Another Team",
                "description": "Another Project",
                "admin": self.admin_id
            }))
        )["id"]

        self.create_board(team_id=another_team_id)

        self.assertEqual(Board.objects.count(), 2)

    def test_board_name_length(self):

        with self.assertRaises(ValueError):
            self.create_board("a" * 65)

    def test_board_description_length(self):

        with self.assertRaises(ValueError):
            self.create_board(description="a" * 129)

    def test_invalid_team_id(self):

        with self.assertRaises(ValueError):
            self.create_board(team_id="invalid-id")

    def test_nonexistent_team(self):

        with self.assertRaises(ValueError):
            self.create_board(
                team_id=str(uuid.uuid4())
            )

    def test_invalid_creation_time(self):

        with self.assertRaises(ValueError):
            self.create_board(
                creation_time="invalid-date"
            )

    def test_board_creation_time_is_preserved(self):

        board_id = self.create_board(
            creation_time="2026-01-01T10:00:00+00:00"
        )

        board = Board.objects.get(id=board_id)

        self.assertEqual(
            board.creation_time.isoformat(),
            "2026-01-01T10:00:00+00:00"
        )

    def test_create_task(self):

        board_id = self.create_board()

        task_id = self.create_task(board_id)

        task = Task.objects.get(id=task_id)

        self.assertEqual(
            task.status, Task.Status.OPEN
        )

        self.assertEqual(
            str(task.user_id), self.member_id
        )

    def test_duplicate_task_title(self):

        board_id = self.create_board()

        self.create_task(board_id)

        with self.assertRaises(ValueError):
            self.create_task(board_id)

    def test_same_task_title_different_boards(self):

        board1_id = self.create_board("Board One")
        board2_id = self.create_board("Board Two")

        self.create_task(board1_id)
        self.create_task(board2_id)

        self.assertEqual(Task.objects.count(), 2)

    def test_task_title_length(self):

        board_id = self.create_board()

        with self.assertRaises(ValueError):
            self.create_task(board_id, "a" * 65)

    def test_task_description_length(self):

        board_id = self.create_board()

        with self.assertRaises(ValueError):
            self.create_task(
                board_id, description="a" * 129
            )

    def test_invalid_task_user(self):

        board_id = self.create_board()

        with self.assertRaises(ValueError):
            self.create_task(
                board_id,
                user_id="invalid-id"
            )

    def test_task_user_not_team_member(self):

        board_id = self.create_board()

        outsider_id = self.create_user("outsider")

        with self.assertRaises(ValueError):
            self.create_task(
                board_id,
                user_id=outsider_id
            )

    def test_add_task_to_closed_board(self):

        board_id = self.create_board()

        self.close_board(board_id)

        with self.assertRaises(ValueError):
            self.create_task(board_id)

    def test_update_task_status(self):

        board_id = self.create_board()

        task_id = self.create_task(board_id)

        self.update_status(task_id, "IN_PROGRESS")

        task = Task.objects.get(id=task_id)

        self.assertEqual(
            task.status, Task.Status.IN_PROGRESS
        )

        self.update_status(task_id, "COMPLETE")

        task.refresh_from_db()

        self.assertEqual(
            task.status, Task.Status.COMPLETE
        )

    def test_invalid_task_status(self):

        board_id = self.create_board()

        task_id = self.create_task(board_id)

        with self.assertRaises(ValueError):
            self.update_status(task_id, "INVALID")

    def test_close_board_with_incomplete_tasks(self):

        board_id = self.create_board()

        self.create_task(board_id)

        with self.assertRaises(ValueError):
            self.close_board(board_id)

        board = Board.objects.get(id=board_id)

        self.assertEqual(
            board.status, Board.Status.OPEN
        )

        self.assertIsNone(board.end_time)

    def test_close_completed_board(self):

        board_id = self.create_board()

        task_id = self.create_task(board_id)

        self.update_status(task_id, "COMPLETE")

        self.close_board(board_id)

        board = Board.objects.get(id=board_id)

        self.assertEqual(
            board.status, Board.Status.CLOSED
        )

        self.assertIsNotNone(board.end_time)

    def test_close_empty_board(self):

        board_id = self.create_board()

        self.close_board(board_id)

        board = Board.objects.get(id=board_id)

        self.assertEqual(
            board.status, Board.Status.CLOSED
        )

    def test_repeated_close_preserves_end_time(self):

        board_id = self.create_board()

        self.close_board(board_id)

        board = Board.objects.get(id=board_id)

        original_end_time = board.end_time

        self.close_board(board_id)

        board.refresh_from_db()

        self.assertEqual(
            board.end_time, original_end_time
        )

    def test_update_task_on_closed_board(self):

        board_id = self.create_board()

        task_id = self.create_task(board_id)

        self.update_status(task_id, "COMPLETE")

        self.close_board(board_id)

        with self.assertRaises(ValueError):
            self.update_status(task_id, "OPEN")

    def test_list_open_boards_only(self):

        open_id = self.create_board("Open Board")

        closed_id = self.create_board("Closed Board")

        self.close_board(closed_id)

        result = json.loads(
            self.board_api.list_boards(json.dumps({
                "id": self.team_id
            }))
        )

        self.assertEqual(result, [{
            "id": open_id,
            "name": "Open Board"
        }])

    def test_empty_board_list(self):

        result = json.loads(
            self.board_api.list_boards(json.dumps({
                "id": self.team_id
            }))
        )

        self.assertEqual(result, [])

    def test_export_board(self):

        board_id = self.create_board()

        task_id = self.create_task(board_id)

        self.update_status(task_id, "COMPLETE")

        with TemporaryDirectory() as temp_dir:

            with override_settings(
                BASE_DIR=Path(temp_dir)
            ):

                result = json.loads(
                    self.board_api.export_board(
                        json.dumps({"id": board_id})
                    )
                )

                output_file = (
                    Path(temp_dir)
                    / "out"
                    / result["out_file"]
                )

                self.assertTrue(output_file.exists())

                self.assertEqual(
                    output_file.suffix, ".txt"
                )

                content = output_file.read_text(
                    encoding="utf-8"
                )

                self.assertIn(
                    "Website Development", content
                )

                self.assertIn(
                    "Develop API", content
                )

                self.assertIn(
                    "100.0%", content
                )

    def test_export_empty_board(self):

        board_id = self.create_board()

        with TemporaryDirectory() as temp_dir:

            with override_settings(
                BASE_DIR=Path(temp_dir)
            ):

                result = json.loads(
                    self.board_api.export_board(
                        json.dumps({"id": board_id})
                    )
                )

                output_file = (
                    Path(temp_dir)
                    / "out"
                    / result["out_file"]
                )

                content = output_file.read_text(
                    encoding="utf-8"
                )

                self.assertIn("0.0%", content)

    def test_export_nonexistent_board(self):

        with self.assertRaises(ValueError):

            self.board_api.export_board(json.dumps({
                "id": str(uuid.uuid4())
            }))

    def test_invalid_json(self):

        with self.assertRaises(ValueError):
            self.board_api.create_board("invalid json")

    def test_missing_board_id_in_task(self):

        with self.assertRaises(ValueError):

            self.board_api.add_task(json.dumps({
                "title": "Test Task",
                "description": "Test",
                "user_id": self.member_id,
                "creation_time": timezone.now().isoformat()
            }))