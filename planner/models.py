
import uuid

from django.db import models
from django.utils import timezone

class User(models.Model):
    """Represents a user of the project planner."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(
        max_length=64,
        unique=True
    )

    display_name = models.CharField(max_length=128)

    creation_time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Team(models.Model):
    """Represents a team responsible for a project."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(
        max_length=64,
        unique=True
    )

    description = models.CharField(
        max_length=128,
        blank=True
    )

    admin = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='administered_teams'
    )

    members = models.ManyToManyField(
        User,
        related_name='teams',
        blank=True
    )

    creation_time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Board(models.Model):
    """Represents a project board belonging to a team."""

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        CLOSED = 'CLOSED', 'Closed'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=64)

    description = models.CharField(
        max_length=128,
        blank=True
    )

    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='boards'
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN
    )

    creation_time = models.DateTimeField(
        default=timezone.now
    )

    end_time = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['team', 'name'],
                name='unique_board_name_per_team'
            )
        ]

    def __str__(self):
        return self.name

class Task(models.Model):
    """Represents a task assigned to a user."""

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETE = 'COMPLETE', 'Complete'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    board = models.ForeignKey(
        Board,
        on_delete=models.CASCADE,
        related_name='tasks'
    )

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='assigned_tasks'
    )

    title = models.CharField(max_length=64)

    description = models.CharField(
        max_length=128,
        blank=True
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.OPEN
    )

    creation_time = models.DateTimeField(
        default=timezone.now
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['board', 'title'],
                name='unique_task_title_per_board'
            )
        ]

    def __str__(self):
        return self.title