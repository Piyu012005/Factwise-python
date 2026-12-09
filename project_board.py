
from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from project_board_base import ProjectBoardBase

from planner.models import User, Team, Board, Task

from planner.validators import (
    parse_request,
    validate_string,
    validate_datetime,
    validate_choice,
    get_object,
    json_response,
    format_datetime,
)

class ProjectBoardAPI(ProjectBoardBase):
    """Concrete implementation of board and task APIs."""

    def create_board(self, request: str) -> str:
        """Create a project board for a team."""

        data = parse_request(request)

        name = validate_string(data, "name", 64)

        description = validate_string(
            data,
            "description",
            128,
            allow_empty=True
        )

        team = get_object(
            Team, data.get("team_id"), "team_id"
        )

        creation_time = validate_datetime(data)

        if Board.objects.filter(
            team=team, name=name
        ).exists():

            raise ValueError(
                "Board name already exists for this team."
            )

        try:
            with transaction.atomic():

                board = Board.objects.create(
                    name=name,
                    description=description,
                    team=team,
                    creation_time=creation_time,
                    status=Board.Status.OPEN
                )

        except IntegrityError as exc:
            raise ValueError(
                "Unable to create board."
            ) from exc

        return json_response({
            "id": str(board.id)
        })

    def close_board(self, request: str) -> str:
        """Close a board only when all tasks are complete."""

        data = parse_request(request)

        with transaction.atomic():

            board = get_object(
                Board, data.get("id")
            )

            # Repeated closure preserves the original end time.
            if board.status == Board.Status.CLOSED:
                return json_response({})

            incomplete_tasks = board.tasks.exclude(
                status=Task.Status.COMPLETE
            ).exists()

            if incomplete_tasks:
                raise ValueError(
                    "Cannot close board. "
                    "All tasks must be COMPLETE."
                )

            board.status = Board.Status.CLOSED
            board.end_time = timezone.now()

            board.save(update_fields=[
                "status",
                "end_time"
            ])

        return json_response({})

    def add_task(self, request: str) -> str:
        """Create a task and assign it to a team member."""

        data = parse_request(request)

        title = validate_string(
            data, "title", 64
        )

        description = validate_string(
            data,
            "description",
            128,
            allow_empty=True
        )

        creation_time = validate_datetime(data)

        try:
            with transaction.atomic():

                board = get_object(
                    Board,
                    data.get("board_id"),
                    "board_id"
                )

                user = get_object(
                    User,
                    data.get("user_id"),
                    "user_id"
                )

                if board.status != Board.Status.OPEN:
                    raise ValueError(
                        "Tasks can only be added to OPEN boards."
                    )

                if not board.team.members.filter(
                    pk=user.pk
                ).exists():

                    raise ValueError(
                        "Assigned user must be a member "
                        "of the board's team."
                    )

                if Task.objects.filter(
                    board=board,
                    title=title
                ).exists():

                    raise ValueError(
                        "Task title already exists "
                        "for this board."
                    )

                task = Task.objects.create(
                    board=board,
                    user=user,
                    title=title,
                    description=description,
                    creation_time=creation_time,
                    status=Task.Status.OPEN
                )

        except IntegrityError as exc:
            raise ValueError(
                "Unable to create task."
            ) from exc

        return json_response({
            "id": str(task.id)
        })

    def update_task_status(self, request: str) -> str:
        """Update the status of an existing task."""

        data = parse_request(request)

        status = validate_choice(
            data,
            "status",
            Task.Status.values
        )

        with transaction.atomic():

            task = get_object(
                Task, data.get("id")
            )

            if task.board.status == Board.Status.CLOSED:
                raise ValueError(
                    "Cannot update tasks on a CLOSED board."
                )

            task.status = status

            task.save(update_fields=["status"])

        return json_response({})

    def list_boards(self, request: str) -> str:
        """Return all OPEN boards belonging to a team."""

        data = parse_request(request)

        team = get_object(
            Team, data.get("id")
        )

        boards = Board.objects.filter(
            team=team,
            status=Board.Status.OPEN
        ).order_by(
            "creation_time", "id"
        )

        result = [
            {
                "id": str(board.id),
                "name": board.name
            }
            for board in boards
        ]

        return json_response(result)
    def export_board(self, request: str) -> str:
        """Export a presentable board report to a TXT file."""

        data = parse_request(request)

        board = get_object(
            Board.objects.select_related("team__admin"),
            data.get("id")
        )

        tasks = list(
            board.tasks.select_related("user").order_by(
                "creation_time", "id"
            )
        )

        total = len(tasks)

        completed = sum(
            task.status == Task.Status.COMPLETE
            for task in tasks
        )

        in_progress = sum(
            task.status == Task.Status.IN_PROGRESS
            for task in tasks
        )

        open_tasks = sum(
            task.status == Task.Status.OPEN
            for task in tasks
        )

        progress = (
            completed / total * 100
            if total else 0
        )

        filled = int(progress / 5)

        progress_bar = (
            "#" * filled + "-" * (20 - filled)
        )

        separator = "=" * 72

        lines = [
            separator,
            "              FACTWISE PROJECT PLANNER",
            "                  PROJECT BOARD REPORT",
            separator,
            "",
            f"Board Name    : {board.name}",
            f"Board ID      : {board.id}",
            f"Team          : {board.team.name}",
            f"Administrator : {board.team.admin.display_name}",
            f"Description   : {board.description}",
            f"Status        : {board.status}",
            f"Created At    : {format_datetime(board.creation_time)}",
            f"Closed At     : {format_datetime(board.end_time) or 'Not closed'}",
            "",
            separator,
            "PROJECT PROGRESS",
            separator,
            "",
            f"Progress      : [{progress_bar}] {progress:.1f}%",
            f"Total Tasks   : {total}",
            f"Completed     : {completed}",
            f"In Progress   : {in_progress}",
            f"Open Tasks    : {open_tasks}",
            "",
        ]

        status_groups = [
            (Task.Status.OPEN, "OPEN TASKS"),
            (Task.Status.IN_PROGRESS, "TASKS IN PROGRESS"),
            (Task.Status.COMPLETE, "COMPLETED TASKS"),
        ]

        for status, heading in status_groups:

            lines.extend([
                separator,
                heading,
                separator,
                ""
            ])

            group = [
                task for task in tasks
                if task.status == status
            ]

            if not group:
                lines.extend([
                    "No tasks in this category.",
                    ""
                ])

            for index, task in enumerate(group, start=1):

                lines.extend([
                    f"Task {index}: {task.title}",
                    f"  Task ID     : {task.id}",
                    f"  Description : {task.description}",
                    f"  Assigned To : {task.user.display_name}",
                    f"  Username    : {task.user.name}",
                    f"  Status      : {task.status}",
                    f"  Created At  : {format_datetime(task.creation_time)}",
                    "-" * 72,
                    ""
                ])

        lines.extend([
            separator,
            f"Generated At: {format_datetime(timezone.now())}",
            "End of Report",
            separator
        ])

        output_directory = Path(settings.BASE_DIR) / "out"

        output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        filename = f"board_{board.id}.txt"

        output_file = output_directory / filename

        output_file.write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8"
        )

        return json_response({
            "out_file": filename
        })