"""
Concrete implementation of ProjectBoardBase using Django ORM.
All input/output is JSON strings as specified in the base class contracts.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "planner.settings")

import django
django.setup()

from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from project_board_base import ProjectBoardBase
from api.models import Board, Task, Team, User

# Resolve the out/ directory relative to this project root
BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "out"
OUT_DIR.mkdir(exist_ok=True)


class ProjectBoardAPI(ProjectBoardBase):
    """
    Implements project board and task management backed by Django ORM.
    """

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _fmt_dt(dt) -> str:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def _get_board(board_id: str) -> Board:
        try:
            return Board.objects.select_related("team").get(id=board_id)
        except (ObjectDoesNotExist, Exception):
            raise ValueError(f"Board with id '{board_id}' not found.")

    @staticmethod
    def _get_team(team_id: str) -> Team:
        try:
            return Team.objects.get(id=team_id)
        except (ObjectDoesNotExist, Exception):
            raise ValueError(f"Team with id '{team_id}' not found.")

    @staticmethod
    def _get_user(user_id: str) -> User:
        try:
            return User.objects.get(id=user_id)
        except (ObjectDoesNotExist, Exception):
            raise ValueError(f"User with id '{user_id}' not found.")

    # ------------------------------------------------------------------
    # API Methods
    # ------------------------------------------------------------------

    def create_board(self, request: str):
        """
        Create a new board for a team.
        Input : {"name": "...", "description": "...", "team_id": "<team_id>",
                 "creation_time": "<ISO datetime>"}
        Output: {"id": "<board_id>"}
        Constraints:
            * name unique per team, <= 64 chars
            * description <= 128 chars
        """
        data = json.loads(request)
        name = data.get("name", "").strip()
        description = data.get("description", "").strip()
        team_id = data.get("team_id")

        if not name:
            raise ValueError("'name' is required.")
        if len(name) > 64:
            raise ValueError("'name' must be at most 64 characters.")
        if len(description) > 128:
            raise ValueError("'description' must be at most 128 characters.")
        if not team_id:
            raise ValueError("'team_id' is required.")

        team = self._get_team(team_id)

        if Board.objects.filter(name=name, team=team).exists():
            raise ValueError(f"Board named '{name}' already exists for team '{team.name}'.")

        board = Board.objects.create(
            name=name,
            description=description,
            team=team,
        )
        return json.dumps({"id": str(board.id)})

    def close_board(self, request: str) -> str:
        """
        Close a board.
        Input : {"id": "<board_id>"}
        Constraints:
            * Board status set to CLOSED with end_time recorded
            * All tasks must be COMPLETE before closing
        """
        data = json.loads(request)
        board_id = data.get("id")
        if not board_id:
            raise ValueError("'id' is required.")

        board = self._get_board(board_id)

        if board.status == Board.Status.CLOSED:
            raise ValueError(f"Board '{board.name}' is already CLOSED.")

        incomplete_tasks = board.tasks.exclude(status=Task.Status.COMPLETE)
        if incomplete_tasks.exists():
            count = incomplete_tasks.count()
            raise ValueError(
                f"Cannot close board: {count} task(s) are not yet COMPLETE."
            )

        board.status = Board.Status.CLOSED
        board.end_time = timezone.now()
        board.save()
        return json.dumps({})

    def add_task(self, request: str) -> str:
        """
        Add a task to a board.
        Input : {"title": "...", "description": "...", "user_id": "<user_id>",
                 "creation_time": "<ISO datetime>"}
        Output: {"id": "<task_id>"}
        Constraints:
            * title unique per board, <= 64 chars
            * description <= 128 chars
            * board must be OPEN
        Note: board_id must be supplied in the request (extended from base spec).
        """
        data = json.loads(request)
        title = data.get("title", "").strip()
        description = data.get("description", "").strip()
        user_id = data.get("user_id")
        board_id = data.get("board_id")

        if not title:
            raise ValueError("'title' is required.")
        if len(title) > 64:
            raise ValueError("'title' must be at most 64 characters.")
        if len(description) > 128:
            raise ValueError("'description' must be at most 128 characters.")
        if not user_id:
            raise ValueError("'user_id' is required.")
        if not board_id:
            raise ValueError("'board_id' is required.")

        board = self._get_board(board_id)

        if board.status != Board.Status.OPEN:
            raise ValueError(f"Cannot add task: board '{board.name}' is not OPEN.")

        if Task.objects.filter(title=title, board=board).exists():
            raise ValueError(f"Task with title '{title}' already exists on board '{board.name}'.")

        user = self._get_user(user_id)
        task = Task.objects.create(
            title=title,
            description=description,
            board=board,
            assigned_user=user,
        )
        return json.dumps({"id": str(task.id)})

    def update_task_status(self, request: str):
        """
        Update the status of a task.
        Input : {"id": "<task_id>", "status": "OPEN|IN_PROGRESS|COMPLETE"}
        """
        data = json.loads(request)
        task_id = data.get("id")
        new_status = data.get("status")

        if not task_id:
            raise ValueError("'id' is required.")
        valid_statuses = {s.value for s in Task.Status}
        if new_status not in valid_statuses:
            raise ValueError(f"'status' must be one of {sorted(valid_statuses)}.")

        try:
            task = Task.objects.get(id=task_id)
        except (ObjectDoesNotExist, Exception):
            raise ValueError(f"Task with id '{task_id}' not found.")

        task.status = new_status
        task.save()
        return json.dumps({})

    def list_boards(self, request: str) -> str:
        """
        List all OPEN boards for a team.
        Input : {"id": "<team_id>"}
        Output: [{"id", "name"}, ...]
        """
        data = json.loads(request)
        team_id = data.get("id")
        if not team_id:
            raise ValueError("'id' is required.")

        team = self._get_team(team_id)
        boards = Board.objects.filter(team=team, status=Board.Status.OPEN)
        result = [{"id": str(b.id), "name": b.name} for b in boards]
        return json.dumps(result)

    def export_board(self, request: str) -> str:
        """
        Export a board to a formatted .txt file in the out/ folder.
        Input : {"id": "<board_id>"}
        Output: {"out_file": "<filename>"}
        """
        data = json.loads(request)
        board_id = data.get("id")
        if not board_id:
            raise ValueError("'id' is required.")

        board = self._get_board(board_id)
        tasks = board.tasks.select_related("assigned_user").all()

        # ---- Build a nicely formatted report ----
        SEP = "=" * 70
        sep_thin = "-" * 70

        lines = [
            SEP,
            f"  BOARD REPORT",
            SEP,
            f"  Name        : {board.name}",
            f"  Description : {board.description}",
            f"  Team        : {board.team.name}",
            f"  Status      : {board.status}",
            f"  Created     : {self._fmt_dt(board.creation_time)}",
        ]
        if board.end_time:
            lines.append(f"  Closed      : {self._fmt_dt(board.end_time)}")
        lines += [SEP, ""]

        # Summary counts
        total = tasks.count()
        open_count = tasks.filter(status=Task.Status.OPEN).count()
        in_prog = tasks.filter(status=Task.Status.IN_PROGRESS).count()
        done = tasks.filter(status=Task.Status.COMPLETE).count()

        lines += [
            f"  TASK SUMMARY  (Total: {total} | Open: {open_count} | "
            f"In-Progress: {in_prog} | Complete: {done})",
            sep_thin,
        ]

        if total == 0:
            lines.append("  No tasks on this board.")
        else:
            status_icon = {
                Task.Status.OPEN: "[ ]",
                Task.Status.IN_PROGRESS: "[~]",
                Task.Status.COMPLETE: "[x]",
            }
            for idx, task in enumerate(tasks, start=1):
                icon = status_icon.get(task.status, "   ")
                lines.append(
                    f"  {idx:>3}. {icon} {task.title:<40}  "
                    f"Assigned: {task.assigned_user.display_name or task.assigned_user.name}"
                )
                if task.description:
                    lines.append(f"          Desc: {task.description}")
                lines.append(
                    f"          Created: {self._fmt_dt(task.creation_time)}  "
                    f"Status: {task.status}"
                )
                lines.append(sep_thin)

        lines += ["", SEP, "  End of Report", SEP]

        report_content = "\n".join(lines)

        # Sanitise board name for filename
        safe_name = "".join(c if c.isalnum() or c in "._- " else "_" for c in board.name)
        safe_name = safe_name.replace(" ", "_")
        filename = f"board_{safe_name}_{str(board.id)[:8]}.txt"
        out_path = OUT_DIR / filename

        out_path.write_text(report_content, encoding="utf-8")

        return json.dumps({"out_file": filename})
