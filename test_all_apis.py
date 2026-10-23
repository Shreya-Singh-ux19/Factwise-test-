"""
End-to-end test script for all three API modules.
Run: python test_all_apis.py
"""
import os
import sys
import json

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "planner.settings")
import django
django.setup()

# Flush all data before tests
from django.test.utils import setup_test_environment
from api.models import User, Team, TeamMembership, Board, Task

# Clean slate
Task.objects.all().delete()
Board.objects.all().delete()
TeamMembership.objects.all().delete()
Team.objects.all().delete()
User.objects.all().delete()

from api.user_api import UserAPI
from api.team_api import TeamAPI
from api.project_board_api import ProjectBoardAPI

user_api = UserAPI()
team_api = TeamAPI()
board_api = ProjectBoardAPI()

PASS = "\033[92m[PASS]\033[0m"
FAIL = "\033[91m[FAIL]\033[0m"

def check(label, condition, detail=""):
    if condition:
        print(f"{PASS} {label}")
    else:
        print(f"{FAIL} {label}  {detail}")
        sys.exit(1)

print("\n" + "="*60)
print("  FACTWISE PLANNER — API TEST SUITE")
print("="*60)

# ------------------------------------------------------------------ #
# USER API TESTS
# ------------------------------------------------------------------ #
print("\n--- UserAPI ---")

# create_user
r = json.loads(user_api.create_user('{"name":"alice","display_name":"Alice A"}'))
alice_id = r["id"]
check("create_user: returns id", "id" in r)

r2 = json.loads(user_api.create_user('{"name":"bob","display_name":"Bob B"}'))
bob_id = r2["id"]

# duplicate name raises
try:
    user_api.create_user('{"name":"alice","display_name":"Dup"}')
    check("create_user: duplicate name raises", False)
except ValueError:
    check("create_user: duplicate name raises", True)

# name too long
try:
    user_api.create_user(json.dumps({"name": "x"*65, "display_name": "ok"}))
    check("create_user: name >64 raises", False)
except ValueError:
    check("create_user: name >64 raises", True)

# list_users
users = json.loads(user_api.list_users())
check("list_users: returns 2 users", len(users) == 2)
check("list_users: has creation_time", "creation_time" in users[0])

# describe_user
desc = json.loads(user_api.describe_user(json.dumps({"id": alice_id})))
check("describe_user: correct name", desc["name"] == "alice")
check("describe_user: has creation_time", "creation_time" in desc)

# describe non-existent
try:
    user_api.describe_user('{"id":"00000000-0000-0000-0000-000000000000"}')
    check("describe_user: bad id raises", False)
except ValueError:
    check("describe_user: bad id raises", True)

# update_user
user_api.update_user(json.dumps({"id": alice_id, "user": {"display_name": "Alice Updated"}}))
desc2 = json.loads(user_api.describe_user(json.dumps({"id": alice_id})))
check("update_user: display_name updated", desc2["display_name"] == "Alice Updated")

# cannot update name
try:
    user_api.update_user(json.dumps({"id": alice_id, "user": {"name": "newname"}}))
    check("update_user: name update raises", False)
except ValueError:
    check("update_user: name update raises", True)

# display_name >128 raises
try:
    user_api.update_user(json.dumps({"id": alice_id, "user": {"display_name": "x"*129}}))
    check("update_user: display_name >128 raises", False)
except ValueError:
    check("update_user: display_name >128 raises", True)


# ------------------------------------------------------------------ #
# TEAM API TESTS
# ------------------------------------------------------------------ #
print("\n--- TeamAPI ---")

# create_team
r = json.loads(team_api.create_team(json.dumps({"name":"Alpha","description":"First team","admin":alice_id})))
alpha_id = r["id"]
check("create_team: returns id", "id" in r)

r2 = json.loads(team_api.create_team(json.dumps({"name":"Beta","description":"Second team","admin":bob_id})))
beta_id = r2["id"]

# duplicate team name raises
try:
    team_api.create_team(json.dumps({"name":"Alpha","description":"Dup","admin":alice_id}))
    check("create_team: duplicate name raises", False)
except ValueError:
    check("create_team: duplicate name raises", True)

# list_teams
teams = json.loads(team_api.list_teams())
check("list_teams: returns 2 teams", len(teams) == 2)

# describe_team
desc = json.loads(team_api.describe_team(json.dumps({"id": alpha_id})))
check("describe_team: correct name", desc["name"] == "Alpha")
check("describe_team: has admin", "admin" in desc)

# update_team
team_api.update_team(json.dumps({"id": alpha_id, "team": {"description": "Updated desc"}}))
desc2 = json.loads(team_api.describe_team(json.dumps({"id": alpha_id})))
check("update_team: description updated", desc2["description"] == "Updated desc")

# add_users_to_team
team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": [bob_id]}))
members = json.loads(team_api.list_team_users(json.dumps({"id": alpha_id})))
check("add_users_to_team: bob added", any(m["id"] == bob_id for m in members))

# no duplicate member on re-add
team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": [bob_id]}))
members2 = json.loads(team_api.list_team_users(json.dumps({"id": alpha_id})))
check("add_users_to_team: no duplicate", len(members2) == len(members))

# get_user_teams
ut = json.loads(user_api.get_user_teams(json.dumps({"id": alice_id})))
check("get_user_teams: alice in Alpha", any(t["name"] == "Alpha" for t in ut))

# remove_users_from_team
team_api.remove_users_from_team(json.dumps({"id": alpha_id, "users": [bob_id]}))
members3 = json.loads(team_api.list_team_users(json.dumps({"id": alpha_id})))
check("remove_users_from_team: bob removed", not any(m["id"] == bob_id for m in members3))

# max members cap test
extra_ids = []
for i in range(49):
    er = json.loads(user_api.create_user(json.dumps({"name": f"user_{i}", "display_name": f"U{i}"})))
    extra_ids.append(er["id"])

# Add 49 new users to alpha (which already has 1 member: alice), total = 50 -> OK
team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": extra_ids}))
m_count = json.loads(team_api.list_team_users(json.dumps({"id": alpha_id})))
check("add_users: 50 members allowed", len(m_count) == 50)

# One more should fail
one_more = json.loads(user_api.create_user(json.dumps({"name": "overflow_user", "display_name": "Overflow"})))
try:
    team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": [one_more["id"]]}))
    check("add_users: >50 members raises", False)
except ValueError:
    check("add_users: >50 members raises", True)


# ------------------------------------------------------------------ #
# PROJECT BOARD API TESTS
# ------------------------------------------------------------------ #
print("\n--- ProjectBoardAPI ---")

# create_board
r = json.loads(board_api.create_board(json.dumps({
    "name": "Sprint-1",
    "description": "First sprint board",
    "team_id": alpha_id,
})))
board1_id = r["id"]
check("create_board: returns id", "id" in r)

# duplicate board name within same team raises
try:
    board_api.create_board(json.dumps({"name": "Sprint-1", "description": "Dup", "team_id": alpha_id}))
    check("create_board: duplicate name same team raises", False)
except ValueError:
    check("create_board: duplicate name same team raises", True)

# Same name on different team is OK
r2 = json.loads(board_api.create_board(json.dumps({
    "name": "Sprint-1",
    "description": "Beta's sprint",
    "team_id": beta_id,
})))
board2_id = r2["id"]
check("create_board: same name different team OK", "id" in r2)

# list_boards
boards = json.loads(board_api.list_boards(json.dumps({"id": alpha_id})))
check("list_boards: 1 OPEN board for alpha", len(boards) == 1)
check("list_boards: has id and name", "id" in boards[0] and "name" in boards[0])

# add_task
r = json.loads(board_api.add_task(json.dumps({
    "title": "Setup repo",
    "description": "Init git and CI",
    "user_id": alice_id,
    "board_id": board1_id,
})))
task1_id = r["id"]
check("add_task: returns id", "id" in r)

r2 = json.loads(board_api.add_task(json.dumps({
    "title": "Write tests",
    "description": "Unit tests",
    "user_id": alice_id,
    "board_id": board1_id,
})))
task2_id = r2["id"]

# duplicate task title on same board raises
try:
    board_api.add_task(json.dumps({
        "title": "Setup repo",
        "description": "Dup",
        "user_id": alice_id,
        "board_id": board1_id,
    }))
    check("add_task: duplicate title raises", False)
except ValueError:
    check("add_task: duplicate title raises", True)

# update_task_status
board_api.update_task_status(json.dumps({"id": task1_id, "status": "IN_PROGRESS"}))
task_obj = Task.objects.get(id=task1_id)
check("update_task_status: IN_PROGRESS set", task_obj.status == "IN_PROGRESS")

# invalid status raises
try:
    board_api.update_task_status(json.dumps({"id": task1_id, "status": "INVALID"}))
    check("update_task_status: invalid status raises", False)
except ValueError:
    check("update_task_status: invalid status raises", True)

# close_board fails when tasks not COMPLETE
try:
    board_api.close_board(json.dumps({"id": board1_id}))
    check("close_board: incomplete tasks raises", False)
except ValueError:
    check("close_board: incomplete tasks raises", True)

# mark both tasks complete then close
board_api.update_task_status(json.dumps({"id": task1_id, "status": "COMPLETE"}))
board_api.update_task_status(json.dumps({"id": task2_id, "status": "COMPLETE"}))
board_api.close_board(json.dumps({"id": board1_id}))
board_obj = Board.objects.get(id=board1_id)
check("close_board: status CLOSED", board_obj.status == "CLOSED")
check("close_board: end_time set", board_obj.end_time is not None)

# closed board no longer in list_boards
boards2 = json.loads(board_api.list_boards(json.dumps({"id": alpha_id})))
check("list_boards: closed board excluded", not any(b["id"] == board1_id for b in boards2))

# cannot add task to closed board
try:
    board_api.add_task(json.dumps({
        "title": "Post-close task",
        "description": "Should fail",
        "user_id": alice_id,
        "board_id": board1_id,
    }))
    check("add_task: closed board raises", False)
except ValueError:
    check("add_task: closed board raises", True)

# export_board
exp = json.loads(board_api.export_board(json.dumps({"id": board1_id})))
check("export_board: returns out_file", "out_file" in exp)
from pathlib import Path
out_file = Path("out") / exp["out_file"]
check("export_board: file exists on disk", out_file.exists())
content = out_file.read_text()
check("export_board: content has board name", "Sprint-1" in content)

# ------------------------------------------------------------------ #
# SUMMARY
# ------------------------------------------------------------------ #
print("\n" + "="*60)
print("  ALL TESTS PASSED")
print("="*60 + "\n")
