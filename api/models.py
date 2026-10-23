import uuid
from django.db import models
from django.utils import timezone


class User(models.Model):
    """Represents a platform user."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=64, unique=True)
    display_name = models.CharField(max_length=128)
    description = models.TextField(blank=True, default="")
    creation_time = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "users"
        ordering = ["creation_time"]

    def __str__(self):
        return self.name


class Team(models.Model):
    """Represents a team. One team manages one project."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=64, unique=True)
    description = models.CharField(max_length=128, blank=True, default="")
    admin = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="administered_teams",
    )
    creation_time = models.DateTimeField(default=timezone.now)
    members = models.ManyToManyField(
        User,
        through="TeamMembership",
        related_name="teams",
        blank=True,
    )

    class Meta:
        db_table = "teams"
        ordering = ["creation_time"]

    def __str__(self):
        return self.name


class TeamMembership(models.Model):
    """Through-table for Team <-> User membership."""
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    joined_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "team_memberships"
        unique_together = ("team", "user")


class Board(models.Model):
    """A project board belonging to a team."""

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=64)
    description = models.CharField(max_length=128, blank=True, default="")
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="boards")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    creation_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "boards"
        unique_together = ("name", "team")
        ordering = ["creation_time"]

    def __str__(self):
        return f"{self.name} [{self.team.name}]"


class Task(models.Model):
    """A task inside a board, assigned to a user."""

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETE = "COMPLETE", "Complete"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=64)
    description = models.CharField(max_length=128, blank=True, default="")
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="tasks")
    assigned_user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="tasks")
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.OPEN)
    creation_time = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "tasks"
        unique_together = ("title", "board")
        ordering = ["creation_time"]

    def __str__(self):
        return f"{self.title} [{self.board.name}]"
