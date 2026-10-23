"""
test_complete.py
Complete test coverage for every method and every constraint
defined in user_base.py, team_base.py, project_board_base.py

Run: python test_complete.py
"""
import os, sys, json
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "planner.settings")
import django; django.setup()

# ── clean slate ──────────────────────────────────────────────────────
from api.models import User, Team, TeamMembership, Board, Task
Task.objects.all().delete()
Board.objects.all().delete()
TeamMembership.objects.all().delete()
Team.objects.all().delete()
User.objects.all().delete()

from api.user_api import UserAPI
from api.team_api import TeamAPI
from api.project_board_api import ProjectBoardAPI
from pathlib import Path

user_api  = UserAPI()
team_api  = TeamAPI()
board_api = ProjectBoardAPI()

passed = 0
failed = 0

def ok(label):
    global passed
    passed += 1
    print(f"  \033[92m[PASS]\033[0m {label}")

def fail(label, reason=""):
    global failed
    failed += 1
    print(f"  \033[91m[FAIL]\033[0m {label}  ← {reason}")

def expect_raises(label, fn):
    try:
        fn()
        fail(label, "expected ValueError but none was raised")
    except ValueError:
        ok(label)
    except Exception as e:
        fail(label, f"unexpected exception: {e}")

def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


# ════════════════════════════════════════════════════════════════
section("USER API — create_user")
# ════════════════════════════════════════════════════════════════

# basic create
r = json.loads(user_api.create_user('{"name":"alice","display_name":"Alice"}'))
alice_id = r["id"]
ok("create_user: returns id") if "id" in r else fail("create_user: returns id")

r2 = json.loads(user_api.create_user('{"name":"bob","display_name":"Bob"}'))
bob_id = r2["id"]

r3 = json.loads(user_api.create_user('{"name":"carol","display_name":"Carol"}'))
carol_id = r3["id"]

# constraint: name must be unique
expect_raises("create_user: duplicate name raises ValueError",
    lambda: user_api.create_user('{"name":"alice","display_name":"X"}'))

# constraint: name max 64 chars
expect_raises("create_user: name > 64 chars raises ValueError",
    lambda: user_api.create_user(json.dumps({"name": "a"*65, "display_name": "ok"})))

# constraint: display_name max 64 chars
expect_raises("create_user: display_name > 64 chars raises ValueError",
    lambda: user_api.create_user(json.dumps({"name": "newuser", "display_name": "d"*65})))

# missing name
expect_raises("create_user: empty name raises ValueError",
    lambda: user_api.create_user('{"name":"","display_name":"X"}'))


# ════════════════════════════════════════════════════════════════
section("USER API — list_users")
# ════════════════════════════════════════════════════════════════

users = json.loads(user_api.list_users())
ok("list_users: returns list") if isinstance(users, list) else fail("list_users: returns list")
ok("list_users: count is 3") if len(users) == 3 else fail("list_users: count is 3", f"got {len(users)}")
ok("list_users: has 'name' field") if "name" in users[0] else fail("list_users: has 'name' field")
ok("list_users: has 'display_name' field") if "display_name" in users[0] else fail("list_users: has 'display_name' field")
ok("list_users: has 'creation_time' field") if "creation_time" in users[0] else fail("list_users: has 'creation_time' field")


# ════════════════════════════════════════════════════════════════
section("USER API — describe_user")
# ════════════════════════════════════════════════════════════════

desc = json.loads(user_api.describe_user(json.dumps({"id": alice_id})))
ok("describe_user: returns correct name") if desc["name"] == "alice" else fail("describe_user: returns correct name")
ok("describe_user: has 'description' field") if "description" in desc else fail("describe_user: has 'description' field")
ok("describe_user: has 'creation_time' field") if "creation_time" in desc else fail("describe_user: has 'creation_time' field")

# non-existent id
expect_raises("describe_user: non-existent id raises ValueError",
    lambda: user_api.describe_user('{"id":"00000000-0000-0000-0000-000000000000"}'))

# missing id
expect_raises("describe_user: missing id raises ValueError",
    lambda: user_api.describe_user('{}'))


# ════════════════════════════════════════════════════════════════
section("USER API — update_user")
# ════════════════════════════════════════════════════════════════

user_api.update_user(json.dumps({"id": alice_id, "user": {"display_name": "Alice Updated"}}))
desc2 = json.loads(user_api.describe_user(json.dumps({"id": alice_id})))
ok("update_user: display_name updated") if desc2["display_name"] == "Alice Updated" else fail("update_user: display_name updated")

user_api.update_user(json.dumps({"id": alice_id, "user": {"description": "Senior dev"}}))
desc3 = json.loads(user_api.describe_user(json.dumps({"id": alice_id})))
ok("update_user: description updated") if desc3["description"] == "Senior dev" else fail("update_user: description updated")

# constraint: name cannot be updated
expect_raises("update_user: name update raises ValueError",
    lambda: user_api.update_user(json.dumps({"id": alice_id, "user": {"name": "newname"}})))

# constraint: display_name max 128 chars
expect_raises("update_user: display_name > 128 chars raises ValueError",
    lambda: user_api.update_user(json.dumps({"id": alice_id, "user": {"display_name": "x"*129}})))

# non-existent user
expect_raises("update_user: non-existent id raises ValueError",
    lambda: user_api.update_user('{"id":"00000000-0000-0000-0000-000000000000","user":{}}'))


# ════════════════════════════════════════════════════════════════
section("USER API — get_user_teams")
# ════════════════════════════════════════════════════════════════

# will populate after team creation; placeholder test on empty
teams_now = json.loads(user_api.get_user_teams(json.dumps({"id": alice_id})))
ok("get_user_teams: returns list") if isinstance(teams_now, list) else fail("get_user_teams: returns list")

expect_raises("get_user_teams: missing id raises ValueError",
    lambda: user_api.get_user_teams('{}'))

expect_raises("get_user_teams: non-existent id raises ValueError",
    lambda: user_api.get_user_teams('{"id":"00000000-0000-0000-0000-000000000000"}'))


# ════════════════════════════════════════════════════════════════
section("TEAM API — create_team")
# ════════════════════════════════════════════════════════════════

r = json.loads(team_api.create_team(json.dumps({"name":"Alpha","description":"First team","admin":alice_id})))
alpha_id = r["id"]
ok("create_team: returns id") if "id" in r else fail("create_team: returns id")

r2 = json.loads(team_api.create_team(json.dumps({"name":"Beta","description":"Second team","admin":bob_id})))
beta_id = r2["id"]

# constraint: name must be unique
expect_raises("create_team: duplicate name raises ValueError",
    lambda: team_api.create_team(json.dumps({"name":"Alpha","description":"Dup","admin":alice_id})))

# constraint: name max 64 chars
expect_raises("create_team: name > 64 chars raises ValueError",
    lambda: team_api.create_team(json.dumps({"name":"t"*65,"description":"ok","admin":alice_id})))

# constraint: description max 128 chars
expect_raises("create_team: description > 128 chars raises ValueError",
    lambda: team_api.create_team(json.dumps({"name":"NewTeam","description":"d"*129,"admin":alice_id})))

# missing admin
expect_raises("create_team: missing admin raises ValueError",
    lambda: team_api.create_team(json.dumps({"name":"NoAdmin","description":"x"})))

# non-existent admin
expect_raises("create_team: non-existent admin raises ValueError",
    lambda: team_api.create_team(json.dumps({"name":"GhostTeam","description":"x","admin":"00000000-0000-0000-0000-000000000000"})))


# ════════════════════════════════════════════════════════════════
section("TEAM API — list_teams")
# ════════════════════════════════════════════════════════════════

teams = json.loads(team_api.list_teams())
ok("list_teams: returns list") if isinstance(teams, list) else fail("list_teams: returns list")
ok("list_teams: count is 2") if len(teams) == 2 else fail("list_teams: count is 2", f"got {len(teams)}")
ok("list_teams: has 'name'") if "name" in teams[0] else fail("list_teams: has 'name'")
ok("list_teams: has 'description'") if "description" in teams[0] else fail("list_teams: has 'description'")
ok("list_teams: has 'creation_time'") if "creation_time" in teams[0] else fail("list_teams: has 'creation_time'")
ok("list_teams: has 'admin'") if "admin" in teams[0] else fail("list_teams: has 'admin'")


# ════════════════════════════════════════════════════════════════
section("TEAM API — describe_team")
# ════════════════════════════════════════════════════════════════

desc = json.loads(team_api.describe_team(json.dumps({"id": alpha_id})))
ok("describe_team: correct name") if desc["name"] == "Alpha" else fail("describe_team: correct name")
ok("describe_team: has 'description'") if "description" in desc else fail("describe_team: has 'description'")
ok("describe_team: has 'creation_time'") if "creation_time" in desc else fail("describe_team: has 'creation_time'")
ok("describe_team: has 'admin'") if "admin" in desc else fail("describe_team: has 'admin'")
ok("describe_team: admin is alice") if desc["admin"] == alice_id else fail("describe_team: admin is alice")

expect_raises("describe_team: non-existent id raises ValueError",
    lambda: team_api.describe_team('{"id":"00000000-0000-0000-0000-000000000000"}'))

expect_raises("describe_team: missing id raises ValueError",
    lambda: team_api.describe_team('{}'))


# ════════════════════════════════════════════════════════════════
section("TEAM API — update_team")
# ════════════════════════════════════════════════════════════════

team_api.update_team(json.dumps({"id": alpha_id, "team": {"description": "Updated desc"}}))
d = json.loads(team_api.describe_team(json.dumps({"id": alpha_id})))
ok("update_team: description updated") if d["description"] == "Updated desc" else fail("update_team: description updated")

team_api.update_team(json.dumps({"id": alpha_id, "team": {"admin": bob_id}}))
d2 = json.loads(team_api.describe_team(json.dumps({"id": alpha_id})))
ok("update_team: admin updated") if d2["admin"] == bob_id else fail("update_team: admin updated")

# restore admin
team_api.update_team(json.dumps({"id": alpha_id, "team": {"admin": alice_id}}))

# constraint: name must be unique on update
expect_raises("update_team: duplicate name raises ValueError",
    lambda: team_api.update_team(json.dumps({"id": alpha_id, "team": {"name": "Beta"}})))

# constraint: name max 64 chars
expect_raises("update_team: name > 64 chars raises ValueError",
    lambda: team_api.update_team(json.dumps({"id": alpha_id, "team": {"name": "n"*65}})))

# constraint: description max 128 chars
expect_raises("update_team: description > 128 chars raises ValueError",
    lambda: team_api.update_team(json.dumps({"id": alpha_id, "team": {"description": "d"*129}})))


# ════════════════════════════════════════════════════════════════
section("TEAM API — add_users_to_team / remove_users_from_team")
# ════════════════════════════════════════════════════════════════

team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": [bob_id, carol_id]}))
members = json.loads(team_api.list_team_users(json.dumps({"id": alpha_id})))
member_ids = [m["id"] for m in members]
ok("add_users_to_team: bob added") if bob_id in member_ids else fail("add_users_to_team: bob added")
ok("add_users_to_team: carol added") if carol_id in member_ids else fail("add_users_to_team: carol added")

# idempotent — re-adding same user should not duplicate
team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": [bob_id]}))
members2 = json.loads(team_api.list_team_users(json.dumps({"id": alpha_id})))
ok("add_users_to_team: idempotent re-add, no duplicates") if len(members2) == len(members) else fail("add_users_to_team: idempotent re-add", f"got {len(members2)} expected {len(members)}")

# constraint: cap at 50 members
# alpha already has alice(admin) + bob + carol = 3 members
# add 47 more to reach 50
extra_ids = []
for i in range(47):
    uid = json.loads(user_api.create_user(json.dumps({"name": f"xuser_{i}", "display_name": f"X{i}"})))["id"]
    extra_ids.append(uid)
team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": extra_ids}))
count_50 = json.loads(team_api.list_team_users(json.dumps({"id": alpha_id})))
ok("add_users_to_team: 50 members allowed") if len(count_50) == 50 else fail("add_users_to_team: 50 members allowed", f"got {len(count_50)}")

# adding one more must fail
overflow = json.loads(user_api.create_user(json.dumps({"name": "overflow_user", "display_name": "OV"})))["id"]
expect_raises("add_users_to_team: >50 members raises ValueError",
    lambda: team_api.add_users_to_team(json.dumps({"id": alpha_id, "users": [overflow]})))

# remove users
team_api.remove_users_from_team(json.dumps({"id": alpha_id, "users": [carol_id]}))
members3 = json.loads(team_api.list_team_users(json.dumps({"id": alpha_id})))
member_ids3 = [m["id"] for m in members3]
ok("remove_users_from_team: carol removed") if carol_id not in member_ids3 else fail("remove_users_from_team: carol removed")
ok("remove_users_from_team: alice still present") if alice_id in member_ids3 else fail("remove_users_from_team: alice still present")


# ════════════════════════════════════════════════════════════════
section("TEAM API — list_team_users")
# ════════════════════════════════════════════════════════════════

lu = json.loads(team_api.list_team_users(json.dumps({"id": beta_id})))
ok("list_team_users: returns list") if isinstance(lu, list) else fail("list_team_users: returns list")
ok("list_team_users: has 'id' field") if "id" in lu[0] else fail("list_team_users: has 'id' field")
ok("list_team_users: has 'name' field") if "name" in lu[0] else fail("list_team_users: has 'name' field")
ok("list_team_users: has 'display_name' field") if "display_name" in lu[0] else fail("list_team_users: has 'display_name' field")

expect_raises("list_team_users: non-existent id raises ValueError",
    lambda: team_api.list_team_users('{"id":"00000000-0000-0000-0000-000000000000"}'))


# ════════════════════════════════════════════════════════════════
section("USER API — get_user_teams (after team creation)")
# ════════════════════════════════════════════════════════════════

ut = json.loads(user_api.get_user_teams(json.dumps({"id": alice_id})))
ok("get_user_teams: alice is in Alpha") if any(t["name"] == "Alpha" for t in ut) else fail("get_user_teams: alice is in Alpha")
ok("get_user_teams: has 'name' field") if "name" in ut[0] else fail("get_user_teams: has 'name' field")
ok("get_user_teams: has 'description' field") if "description" in ut[0] else fail("get_user_teams: has 'description' field")
ok("get_user_teams: has 'creation_time' field") if "creation_time" in ut[0] else fail("get_user_teams: has 'creation_time' field")


# ════════════════════════════════════════════════════════════════
section("PROJECT BOARD API — create_board")
# ════════════════════════════════════════════════════════════════

r = json.loads(board_api.create_board(json.dumps({"name":"Sprint-1","description":"First sprint","team_id":alpha_id})))
board1_id = r["id"]
ok("create_board: returns id") if "id" in r else fail("create_board: returns id")

# constraint: name unique per team
expect_raises("create_board: duplicate name same team raises ValueError",
    lambda: board_api.create_board(json.dumps({"name":"Sprint-1","description":"Dup","team_id":alpha_id})))

# same name on DIFFERENT team is allowed
r2 = json.loads(board_api.create_board(json.dumps({"name":"Sprint-1","description":"Beta sprint","team_id":beta_id})))
board2_id = r2["id"]
ok("create_board: same name on different team is OK") if "id" in r2 else fail("create_board: same name on different team is OK")

# constraint: name max 64 chars
expect_raises("create_board: name > 64 chars raises ValueError",
    lambda: board_api.create_board(json.dumps({"name":"b"*65,"description":"ok","team_id":alpha_id})))

# constraint: description max 128 chars
expect_raises("create_board: description > 128 chars raises ValueError",
    lambda: board_api.create_board(json.dumps({"name":"BoardX","description":"d"*129,"team_id":alpha_id})))

# missing team_id
expect_raises("create_board: missing team_id raises ValueError",
    lambda: board_api.create_board(json.dumps({"name":"BoardY","description":"ok"})))

# non-existent team
expect_raises("create_board: non-existent team_id raises ValueError",
    lambda: board_api.create_board(json.dumps({"name":"BoardZ","description":"ok","team_id":"00000000-0000-0000-0000-000000000000"})))


# ════════════════════════════════════════════════════════════════
section("PROJECT BOARD API — list_boards")
# ════════════════════════════════════════════════════════════════

boards = json.loads(board_api.list_boards(json.dumps({"id": alpha_id})))
ok("list_boards: returns list") if isinstance(boards, list) else fail("list_boards: returns list")
ok("list_boards: 1 open board for alpha") if len(boards) == 1 else fail("list_boards: 1 open board for alpha", f"got {len(boards)}")
ok("list_boards: has 'id' field") if "id" in boards[0] else fail("list_boards: has 'id' field")
ok("list_boards: has 'name' field") if "name" in boards[0] else fail("list_boards: has 'name' field")
ok("list_boards: board1 is listed") if boards[0]["id"] == board1_id else fail("list_boards: board1 is listed")

expect_raises("list_boards: non-existent team raises ValueError",
    lambda: board_api.list_boards('{"id":"00000000-0000-0000-0000-000000000000"}'))


# ════════════════════════════════════════════════════════════════
section("PROJECT BOARD API — add_task")
# ════════════════════════════════════════════════════════════════

r = json.loads(board_api.add_task(json.dumps({"title":"Task 1","description":"Do A","user_id":alice_id,"board_id":board1_id})))
task1_id = r["id"]
ok("add_task: returns id") if "id" in r else fail("add_task: returns id")

r2 = json.loads(board_api.add_task(json.dumps({"title":"Task 2","description":"Do B","user_id":bob_id,"board_id":board1_id})))
task2_id = r2["id"]

r3 = json.loads(board_api.add_task(json.dumps({"title":"Task 3","description":"Do C","user_id":alice_id,"board_id":board1_id})))
task3_id = r3["id"]

# constraint: title unique per board
expect_raises("add_task: duplicate title same board raises ValueError",
    lambda: board_api.add_task(json.dumps({"title":"Task 1","description":"Dup","user_id":alice_id,"board_id":board1_id})))

# same title on different board is OK
r4 = json.loads(board_api.add_task(json.dumps({"title":"Task 1","description":"Beta task","user_id":bob_id,"board_id":board2_id})))
ok("add_task: same title on different board is OK") if "id" in r4 else fail("add_task: same title on different board is OK")

# constraint: title max 64 chars
expect_raises("add_task: title > 64 chars raises ValueError",
    lambda: board_api.add_task(json.dumps({"title":"t"*65,"description":"ok","user_id":alice_id,"board_id":board1_id})))

# constraint: description max 128 chars
expect_raises("add_task: description > 128 chars raises ValueError",
    lambda: board_api.add_task(json.dumps({"title":"TaskX","description":"d"*129,"user_id":alice_id,"board_id":board1_id})))

# missing board_id
expect_raises("add_task: missing board_id raises ValueError",
    lambda: board_api.add_task(json.dumps({"title":"TaskY","description":"ok","user_id":alice_id})))

# non-existent user
expect_raises("add_task: non-existent user_id raises ValueError",
    lambda: board_api.add_task(json.dumps({"title":"TaskZ","description":"ok","user_id":"00000000-0000-0000-0000-000000000000","board_id":board1_id})))


# ════════════════════════════════════════════════════════════════
section("PROJECT BOARD API — update_task_status")
# ════════════════════════════════════════════════════════════════

board_api.update_task_status(json.dumps({"id": task1_id, "status": "IN_PROGRESS"}))
t = Task.objects.get(id=task1_id)
ok("update_task_status: OPEN → IN_PROGRESS") if t.status == "IN_PROGRESS" else fail("update_task_status: OPEN → IN_PROGRESS")

board_api.update_task_status(json.dumps({"id": task1_id, "status": "COMPLETE"}))
t.refresh_from_db()
ok("update_task_status: IN_PROGRESS → COMPLETE") if t.status == "COMPLETE" else fail("update_task_status: IN_PROGRESS → COMPLETE")

board_api.update_task_status(json.dumps({"id": task1_id, "status": "OPEN"}))
t.refresh_from_db()
ok("update_task_status: COMPLETE → OPEN (reopen allowed)") if t.status == "OPEN" else fail("update_task_status: reopen")

# constraint: invalid status
expect_raises("update_task_status: invalid status raises ValueError",
    lambda: board_api.update_task_status(json.dumps({"id": task1_id, "status": "INVALID"})))

expect_raises("update_task_status: empty status raises ValueError",
    lambda: board_api.update_task_status(json.dumps({"id": task1_id, "status": ""})))

# non-existent task
expect_raises("update_task_status: non-existent task raises ValueError",
    lambda: board_api.update_task_status('{"id":"00000000-0000-0000-0000-000000000000","status":"OPEN"}'))


# ════════════════════════════════════════════════════════════════
section("PROJECT BOARD API — close_board")
# ════════════════════════════════════════════════════════════════

# all tasks are OPEN — should fail
expect_raises("close_board: fails when tasks are OPEN",
    lambda: board_api.close_board(json.dumps({"id": board1_id})))

# mark task1 IN_PROGRESS — still should fail
board_api.update_task_status(json.dumps({"id": task1_id, "status": "IN_PROGRESS"}))
expect_raises("close_board: fails when tasks are IN_PROGRESS",
    lambda: board_api.close_board(json.dumps({"id": board1_id})))

# mark all COMPLETE
board_api.update_task_status(json.dumps({"id": task1_id, "status": "COMPLETE"}))
board_api.update_task_status(json.dumps({"id": task2_id, "status": "COMPLETE"}))
board_api.update_task_status(json.dumps({"id": task3_id, "status": "COMPLETE"}))

board_api.close_board(json.dumps({"id": board1_id}))
b = Board.objects.get(id=board1_id)
ok("close_board: status set to CLOSED") if b.status == "CLOSED" else fail("close_board: status set to CLOSED")
ok("close_board: end_time recorded") if b.end_time is not None else fail("close_board: end_time recorded")

# constraint: cannot close already-closed board
expect_raises("close_board: already CLOSED board raises ValueError",
    lambda: board_api.close_board(json.dumps({"id": board1_id})))

# constraint: cannot add task to CLOSED board
expect_raises("add_task: CLOSED board raises ValueError",
    lambda: board_api.add_task(json.dumps({"title":"PostClose","description":"x","user_id":alice_id,"board_id":board1_id})))

# list_boards should NOT include closed board
boards2 = json.loads(board_api.list_boards(json.dumps({"id": alpha_id})))
ok("list_boards: CLOSED board excluded") if not any(b["id"] == board1_id for b in boards2) else fail("list_boards: CLOSED board excluded")

# non-existent board
expect_raises("close_board: non-existent board raises ValueError",
    lambda: board_api.close_board('{"id":"00000000-0000-0000-0000-000000000000"}'))


# ════════════════════════════════════════════════════════════════
section("PROJECT BOARD API — export_board")
# ════════════════════════════════════════════════════════════════

exp = json.loads(board_api.export_board(json.dumps({"id": board1_id})))
ok("export_board: returns 'out_file' key") if "out_file" in exp else fail("export_board: returns 'out_file' key")

out_path = Path("out") / exp["out_file"]
ok("export_board: file created in out/ folder") if out_path.exists() else fail("export_board: file created in out/ folder")
ok("export_board: file is .txt") if exp["out_file"].endswith(".txt") else fail("export_board: file is .txt")

content = out_path.read_text()
ok("export_board: content has board name") if "Sprint-1" in content else fail("export_board: content has board name")
ok("export_board: content has team name") if "Alpha" in content else fail("export_board: content has team name")
ok("export_board: content has CLOSED status") if "CLOSED" in content else fail("export_board: content has CLOSED status")
ok("export_board: content has task titles") if "Task 1" in content else fail("export_board: content has task titles")
ok("export_board: content has COMPLETE marker") if "[x]" in content else fail("export_board: content has COMPLETE marker")

# export OPEN board too (board2 is still open)
exp2 = json.loads(board_api.export_board(json.dumps({"id": board2_id})))
ok("export_board: OPEN board export works") if "out_file" in exp2 else fail("export_board: OPEN board export works")

expect_raises("export_board: non-existent board raises ValueError",
    lambda: board_api.export_board('{"id":"00000000-0000-0000-0000-000000000000"}'))


# ════════════════════════════════════════════════════════════════
# FINAL REPORT
# ════════════════════════════════════════════════════════════════
total = passed + failed
print(f"\n{'='*60}")
print(f"  RESULTS: {passed}/{total} tests passed", end="")
if failed == 0:
    print(f"  \033[92m— ALL PASSED ✓\033[0m")
else:
    print(f"  \033[91m— {failed} FAILED ✗\033[0m")
print(f"{'='*60}\n")

if failed > 0:
    sys.exit(1)
