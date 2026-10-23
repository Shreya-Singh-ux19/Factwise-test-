"""
demo.py — Full walkthrough of the Factwise Team Project Planner.

Run:  python demo.py

This script demonstrates every API method with printed output.
"""
import os
import json

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "planner.settings")
import django
django.setup()

# Clean slate for a fresh demo
from api.models import User, Team, TeamMembership, Board, Task
Task.objects.all().delete()
Board.objects.all().delete()
TeamMembership.objects.all().delete()
Team.objects.all().delete()
User.objects.all().delete()

from api.user_api import UserAPI
from api.team_api import TeamAPI
from api.project_board_api import ProjectBoardAPI

user_api   = UserAPI()
team_api   = TeamAPI()
board_api  = ProjectBoardAPI()

SEP  = "=" * 60
sep2 = "-" * 60

def pretty(label, raw_json):
    data = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
    print(f"\n  {label}")
    print(f"  {json.dumps(data, indent=4)}")


# ──────────────────────────────────────────────
# 1. USER MANAGEMENT
# ──────────────────────────────────────────────
print(f"\n{SEP}")
print("  STEP 1 — USER MANAGEMENT")
print(SEP)

# Create users
alice_id = json.loads(user_api.create_user('{"name":"alice","display_name":"Alice Smith"}'))["id"]
bob_id   = json.loads(user_api.create_user('{"name":"bob","display_name":"Bob Jones"}'))["id"]
carol_id = json.loads(user_api.create_user('{"name":"carol","display_name":"Carol White"}'))["id"]
print(f"\n  Created 3 users:")
print(f"    alice  → {alice_id}")
print(f"    bob    → {bob_id}")
print(f"    carol  → {carol_id}")

# List all users
pretty("list_users():", user_api.list_users())

# Describe a user
pretty(f"describe_user(alice):", user_api.describe_user(json.dumps({"id": alice_id})))

# Update a user
user_api.update_user(json.dumps({
    "id": alice_id,
    "user": {"display_name": "Alice A. Smith", "description": "Lead developer"}
}))
pretty("describe_user(alice) after update:", user_api.describe_user(json.dumps({"id": alice_id})))

# Error: duplicate name
print(f"\n  [Testing constraint] create_user with duplicate name 'alice':")
try:
    user_api.create_user('{"name":"alice","display_name":"Dup"}')
except ValueError as e:
    print(f"    → ValueError raised as expected: {e}")

# Error: name > 64 chars
print(f"\n  [Testing constraint] create_user with name > 64 chars:")
try:
    user_api.create_user(json.dumps({"name": "a"*65, "display_name": "Too Long"}))
except ValueError as e:
    print(f"    → ValueError raised as expected: {e}")


# ──────────────────────────────────────────────
# 2. TEAM MANAGEMENT
# ──────────────────────────────────────────────
print(f"\n{SEP}")
print("  STEP 2 — TEAM MANAGEMENT")
print(SEP)

# Create teams
alpha_id = json.loads(team_api.create_team(json.dumps({
    "name": "Alpha Team",
    "description": "Frontend squad",
    "admin": alice_id
})))["id"]

beta_id = json.loads(team_api.create_team(json.dumps({
    "name": "Beta Team",
    "description": "Backend squad",
    "admin": bob_id
})))["id"]

print(f"\n  Created 2 teams:")
print(f"    Alpha Team → {alpha_id}")
print(f"    Beta Team  → {beta_id}")

# List all teams
pretty("list_teams():", team_api.list_teams())

# Describe a team
pretty("describe_team(Alpha Team):", team_api.describe_team(json.dumps({"id": alpha_id})))

# Add users to team
team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": [bob_id, carol_id]}))
pretty("list_team_users(Alpha Team) after adding bob + carol:", team_api.list_team_users(json.dumps({"id": alpha_id})))

# Get teams for a user
pretty("get_user_teams(bob):", user_api.get_user_teams(json.dumps({"id": bob_id})))

# Remove a user from team
team_api.remove_users_from_team(json.dumps({"id": alpha_id, "users": [carol_id]}))
pretty("list_team_users(Alpha Team) after removing carol:", team_api.list_team_users(json.dumps({"id": alpha_id})))

# Update team
team_api.update_team(json.dumps({"id": alpha_id, "team": {"description": "Full-stack squad"}}))
pretty("describe_team(Alpha Team) after update:", team_api.describe_team(json.dumps({"id": alpha_id})))

# Error: duplicate team name
print(f"\n  [Testing constraint] create_team with duplicate name 'Alpha Team':")
try:
    team_api.create_team(json.dumps({"name": "Alpha Team", "description": "Dup", "admin": alice_id}))
except ValueError as e:
    print(f"    → ValueError raised as expected: {e}")


# ──────────────────────────────────────────────
# 3. PROJECT BOARD MANAGEMENT
# ──────────────────────────────────────────────
print(f"\n{SEP}")
print("  STEP 3 — PROJECT BOARD MANAGEMENT")
print(SEP)

# Create a board
board_id = json.loads(board_api.create_board(json.dumps({
    "name": "Sprint-1",
    "description": "Initial sprint board",
    "team_id": alpha_id
})))["id"]
print(f"\n  Created board: Sprint-1 → {board_id}")

# List open boards
pretty("list_boards(Alpha Team) — open boards:", board_api.list_boards(json.dumps({"id": alpha_id})))

# Add tasks
task1_id = json.loads(board_api.add_task(json.dumps({
    "title": "Setup project repo",
    "description": "Init Git, CI pipeline, README",
    "user_id": alice_id,
    "board_id": board_id
})))["id"]

task2_id = json.loads(board_api.add_task(json.dumps({
    "title": "Design database schema",
    "description": "ERD + Django models",
    "user_id": bob_id,
    "board_id": board_id
})))["id"]

task3_id = json.loads(board_api.add_task(json.dumps({
    "title": "Implement REST endpoints",
    "description": "CRUD APIs for all entities",
    "user_id": alice_id,
    "board_id": board_id
})))["id"]

print(f"\n  Added 3 tasks to Sprint-1")
print(f"    task1: Setup project repo    → {task1_id}")
print(f"    task2: Design database schema → {task2_id}")
print(f"    task3: Implement REST endpoints → {task3_id}")

# Update task statuses
board_api.update_task_status(json.dumps({"id": task1_id, "status": "IN_PROGRESS"}))
board_api.update_task_status(json.dumps({"id": task2_id, "status": "COMPLETE"}))
print("\n  Updated task1 → IN_PROGRESS, task2 → COMPLETE")

# Error: try closing board with incomplete tasks
print(f"\n  [Testing constraint] close_board with incomplete tasks:")
try:
    board_api.close_board(json.dumps({"id": board_id}))
except ValueError as e:
    print(f"    → ValueError raised as expected: {e}")

# Export board mid-sprint (before closing)
exp = json.loads(board_api.export_board(json.dumps({"id": board_id})))
print(f"\n  Exported board report → out/{exp['out_file']}")

# Complete remaining tasks and close the board
board_api.update_task_status(json.dumps({"id": task1_id, "status": "COMPLETE"}))
board_api.update_task_status(json.dumps({"id": task3_id, "status": "COMPLETE"}))
board_api.close_board(json.dumps({"id": board_id}))
print("\n  All tasks marked COMPLETE. Board closed successfully.")

# List boards — should now be empty (all closed)
pretty("list_boards(Alpha Team) after closing — should be []:", board_api.list_boards(json.dumps({"id": alpha_id})))

# Export final closed board report
exp2 = json.loads(board_api.export_board(json.dumps({"id": board_id})))
print(f"\n  Final board report exported → out/{exp2['out_file']}")

# Error: add task to closed board
print(f"\n  [Testing constraint] add_task to a CLOSED board:")
try:
    board_api.add_task(json.dumps({
        "title": "Post-close task",
        "description": "Should fail",
        "user_id": alice_id,
        "board_id": board_id
    }))
except ValueError as e:
    print(f"    → ValueError raised as expected: {e}")


# ──────────────────────────────────────────────
# 4. PRINT THE EXPORTED REPORT
# ──────────────────────────────────────────────
print(f"\n{SEP}")
print("  STEP 4 — EXPORTED BOARD REPORT (final)")
print(SEP)
from pathlib import Path
report_path = Path("out") / exp2["out_file"]
print(report_path.read_text())

print(f"{SEP}")
print("  DEMO COMPLETE — all APIs exercised successfully")
print(f"{SEP}\n")
