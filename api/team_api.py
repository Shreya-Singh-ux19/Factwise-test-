"""
Concrete implementation of TeamBase using Django ORM.
All input/output is JSON strings as specified in the base class contracts.
"""
import json
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "planner.settings")

import django
django.setup()

from django.core.exceptions import ObjectDoesNotExist

from team_base import TeamBase
from api.models import User, Team, TeamMembership

MAX_TEAM_MEMBERS = 50


class TeamAPI(TeamBase):
    """
    Implements team management backed by Django ORM (SQLite in db/).
    """

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _fmt_dt(dt) -> str:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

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

    def create_team(self, request: str) -> str:
        """
        Create a new team.
        Input : {"name": "...", "description": "...", "admin": "<user_id>"}
        Output: {"id": "<team_id>"}
        Constraints:
            * name must be unique, <= 64 chars
            * description <= 128 chars
        """
        data = json.loads(request)
        name = data.get("name", "").strip()
        description = data.get("description", "").strip()
        admin_id = data.get("admin")

        if not name:
            raise ValueError("'name' is required.")
        if len(name) > 64:
            raise ValueError("'name' must be at most 64 characters.")
        if len(description) > 128:
            raise ValueError("'description' must be at most 128 characters.")
        if not admin_id:
            raise ValueError("'admin' (user id) is required.")
        if Team.objects.filter(name=name).exists():
            raise ValueError(f"Team with name '{name}' already exists.")

        admin_user = self._get_user(admin_id)
        team = Team.objects.create(name=name, description=description, admin=admin_user)
        # Admin is also a member of the team by default
        TeamMembership.objects.create(team=team, user=admin_user)
        return json.dumps({"id": str(team.id)})

    def list_teams(self) -> str:
        """
        List all teams.
        Output: [{"name", "description", "creation_time", "admin"}, ...]
        """
        teams = Team.objects.select_related("admin").all()
        result = [
            {
                "name": t.name,
                "description": t.description,
                "creation_time": self._fmt_dt(t.creation_time),
                "admin": str(t.admin_id),
            }
            for t in teams
        ]
        return json.dumps(result)

    def describe_team(self, request: str) -> str:
        """
        Describe a single team.
        Input : {"id": "<team_id>"}
        Output: {"name", "description", "creation_time", "admin"}
        """
        data = json.loads(request)
        team_id = data.get("id")
        if not team_id:
            raise ValueError("'id' is required.")

        team = self._get_team(team_id)
        return json.dumps({
            "name": team.name,
            "description": team.description,
            "creation_time": self._fmt_dt(team.creation_time),
            "admin": str(team.admin_id),
        })

    def update_team(self, request: str) -> str:
        """
        Update team attributes.
        Input : {"id": "<team_id>", "team": {"name": "...", "description": "...", "admin": "<user_id>"}}
        Output: {}
        Constraints:
            * name must be unique, <= 64 chars
            * description <= 128 chars
        """
        data = json.loads(request)
        team_id = data.get("id")
        update_data = data.get("team", {})

        if not team_id:
            raise ValueError("'id' is required.")

        team = self._get_team(team_id)

        new_name = update_data.get("name")
        if new_name is not None:
            new_name = new_name.strip()
            if len(new_name) > 64:
                raise ValueError("'name' must be at most 64 characters.")
            if new_name != team.name and Team.objects.filter(name=new_name).exists():
                raise ValueError(f"Team with name '{new_name}' already exists.")
            team.name = new_name

        new_desc = update_data.get("description")
        if new_desc is not None:
            if len(new_desc) > 128:
                raise ValueError("'description' must be at most 128 characters.")
            team.description = new_desc

        new_admin_id = update_data.get("admin")
        if new_admin_id is not None:
            admin_user = self._get_user(new_admin_id)
            team.admin = admin_user

        team.save()
        return json.dumps({})

    def add_users_to_team(self, request: str):
        """
        Add users to a team.
        Input : {"id": "<team_id>", "users": ["user_id1", "user_id2"]}
        Constraint: max 50 members per team.
        """
        data = json.loads(request)
        team_id = data.get("id")
        user_ids = data.get("users", [])

        if not team_id:
            raise ValueError("'id' is required.")

        team = self._get_team(team_id)
        current_count = TeamMembership.objects.filter(team=team).count()

        # Deduplicate incoming list
        unique_new_ids = list(dict.fromkeys(user_ids))

        # Only count users not already in the team
        already_members = set(
            TeamMembership.objects.filter(team=team, user_id__in=unique_new_ids)
            .values_list("user_id", flat=True)
        )
        actually_new = [uid for uid in unique_new_ids if str(uid) not in [str(x) for x in already_members]]

        if current_count + len(actually_new) > MAX_TEAM_MEMBERS:
            raise ValueError(
                f"Cannot add {len(actually_new)} users: team would exceed the {MAX_TEAM_MEMBERS} member limit."
            )

        for uid in unique_new_ids:
            user = self._get_user(uid)
            TeamMembership.objects.get_or_create(team=team, user=user)

        return json.dumps({})

    def remove_users_from_team(self, request: str):
        """
        Remove users from a team.
        Input : {"id": "<team_id>", "users": ["user_id1", "user_id2"]}
        """
        data = json.loads(request)
        team_id = data.get("id")
        user_ids = data.get("users", [])

        if not team_id:
            raise ValueError("'id' is required.")

        team = self._get_team(team_id)

        for uid in user_ids:
            TeamMembership.objects.filter(team=team, user_id=uid).delete()

        return json.dumps({})

    def list_team_users(self, request: str):
        """
        List all members of a team.
        Input : {"id": "<team_id>"}
        Output: [{"id", "name", "display_name"}, ...]
        """
        data = json.loads(request)
        team_id = data.get("id")
        if not team_id:
            raise ValueError("'id' is required.")

        team = self._get_team(team_id)
        memberships = TeamMembership.objects.filter(team=team).select_related("user")
        result = [
            {
                "id": str(m.user.id),
                "name": m.user.name,
                "display_name": m.user.display_name,
            }
            for m in memberships
        ]
        return json.dumps(result)
