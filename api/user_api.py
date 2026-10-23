"""
Concrete implementation of UserBase using Django ORM.
All input/output is JSON strings as specified in the base class contracts.
"""
import json
import os

# Bootstrap Django settings before any model imports
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "planner.settings")

import django
django.setup()

from django.core.exceptions import ObjectDoesNotExist

from user_base import UserBase
from api.models import User, Team


class UserAPI(UserBase):
    """
    Implements user management backed by Django ORM (SQLite in db/).
    """

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _fmt_dt(dt) -> str:
        """Format a datetime to ISO-8601 string."""
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # ------------------------------------------------------------------
    # API Methods
    # ------------------------------------------------------------------

    def create_user(self, request: str) -> str:
        """
        Create a new user.
        Input : {"name": "<user_name>", "display_name": "<display_name>"}
        Output: {"id": "<user_id>"}
        Constraints:
            * name must be unique
            * name <= 64 chars
            * display_name <= 64 chars
        """
        data = json.loads(request)
        name = data.get("name", "").strip()
        display_name = data.get("display_name", "").strip()

        if not name:
            raise ValueError("'name' is required.")
        if len(name) > 64:
            raise ValueError("'name' must be at most 64 characters.")
        if len(display_name) > 64:
            raise ValueError("'display_name' must be at most 64 characters.")
        if User.objects.filter(name=name).exists():
            raise ValueError(f"User with name '{name}' already exists.")

        user = User.objects.create(name=name, display_name=display_name)
        return json.dumps({"id": str(user.id)})

    def list_users(self) -> str:
        """
        List all users.
        Output: [{"name", "display_name", "creation_time"}, ...]
        """
        users = User.objects.all()
        result = [
            {
                "name": u.name,
                "display_name": u.display_name,
                "creation_time": self._fmt_dt(u.creation_time),
            }
            for u in users
        ]
        return json.dumps(result)

    def describe_user(self, request: str) -> str:
        """
        Describe a single user.
        Input : {"id": "<user_id>"}
        Output: {"name", "description", "creation_time"}
        """
        data = json.loads(request)
        user_id = data.get("id")
        if not user_id:
            raise ValueError("'id' is required.")

        try:
            user = User.objects.get(id=user_id)
        except (ObjectDoesNotExist, Exception):
            raise ValueError(f"User with id '{user_id}' not found.")

        return json.dumps({
            "name": user.name,
            "display_name": user.display_name,
            "description": user.description,
            "creation_time": self._fmt_dt(user.creation_time),
        })

    def update_user(self, request: str) -> str:
        """
        Update a user's display_name and/or description.
        Input : {"id": "<user_id>", "user": {"display_name": "...", "description": "..."}}
        Output: {}
        Constraints:
            * name cannot be updated
            * display_name <= 128 chars
        """
        data = json.loads(request)
        user_id = data.get("id")
        update_data = data.get("user", {})

        if not user_id:
            raise ValueError("'id' is required.")

        try:
            user = User.objects.get(id=user_id)
        except (ObjectDoesNotExist, Exception):
            raise ValueError(f"User with id '{user_id}' not found.")

        if "name" in update_data:
            raise ValueError("'name' cannot be updated.")

        display_name = update_data.get("display_name")
        if display_name is not None:
            if len(display_name) > 128:
                raise ValueError("'display_name' must be at most 128 characters.")
            user.display_name = display_name

        description = update_data.get("description")
        if description is not None:
            user.description = description

        user.save()
        return json.dumps({})

    def get_user_teams(self, request: str) -> str:
        """
        Return teams that a user belongs to.
        Input : {"id": "<user_id>"}
        Output: [{"name", "description", "creation_time"}, ...]
        """
        data = json.loads(request)
        user_id = data.get("id")
        if not user_id:
            raise ValueError("'id' is required.")

        try:
            user = User.objects.get(id=user_id)
        except (ObjectDoesNotExist, Exception):
            raise ValueError(f"User with id '{user_id}' not found.")

        teams = user.teams.all()
        result = [
            {
                "name": t.name,
                "description": t.description,
                "creation_time": self._fmt_dt(t.creation_time),
            }
            for t in teams
        ]
        return json.dumps(result)
