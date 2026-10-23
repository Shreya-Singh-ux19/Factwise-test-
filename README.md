# Factwise Team Project Planner

A backend tool for managing users, teams, and project boards, built with **Django 6** and **SQLite** for local file-based persistence.

---

## Project Structure

```
factwise-python/
├── api/                        # Django app — models + API implementations
│   ├── migrations/             # Auto-generated DB migrations
│   ├── models.py               # ORM models: User, Team, TeamMembership, Board, Task
│   ├── user_api.py             # UserBase concrete implementation
│   ├── team_api.py             # TeamBase concrete implementation
│   └── project_board_api.py   # ProjectBoardBase concrete implementation
├── planner/                    # Django project config (settings, urls, wsgi)
├── db/                         # SQLite database file (planner.db)
├── out/                        # Exported board report files (.txt)
├── user_base.py                # Provided base class
├── team_base.py                # Provided base class
├── project_board_base.py       # Provided base class
├── test_all_apis.py            # End-to-end test suite (37 assertions)
├── manage.py                   # Django CLI
└── requirements.txt
```

---

## Setup & Run

```bash
# Install dependencies
pip install -r requirements.txt

# Apply migrations (creates db/planner.db)
python manage.py migrate

# Run the full test suite
python test_all_apis.py
```

---

## Design Decisions

### Why Django ORM (not raw file I/O)?

The problem says *"local file storage for persistence"* and allows free choice of format. SQLite is a single-file database stored entirely in `db/planner.db` — it satisfies the "local file" requirement while giving us:

- **ACID transactions** — no partial writes or corrupt state.
- **Referential integrity** — foreign keys prevent orphaned tasks/boards.
- **Zero configuration** — no separate DB server needed.
- **Django ORM** — clean, expressive queries without raw SQL.

### Module design

Each API class (`UserAPI`, `TeamAPI`, `ProjectBoardAPI`) extends its base class and is fully self-contained. Django's ORM is bootstrapped once at import time via `django.setup()`, so callers don't need to configure anything — just import and call.

### UUIDs as primary keys

All entities use UUID v4 primary keys. This avoids sequential-ID guessing, keeps IDs globally unique, and matches the JSON API contract (`"id": "<some_id>"`).

### `add_task` — board_id in request

The base class `add_task` signature doesn't include a `board_id` in the sample JSON, but a task cannot exist without knowing which board it belongs to. I added `board_id` to the request payload — this is the only sensible interpretation and is documented in the method's docstring.

### Admin auto-membership

When a team is created, the admin user is automatically added as a member. This avoids a state where a team's admin isn't listed in `list_team_users`.

### 50-member cap logic

Only **net-new** members count against the cap, so re-adding existing members is idempotent and doesn't incorrectly trigger the limit.

### export_board format

The board export produces a human-readable ASCII report in `out/board_<name>_<id_prefix>.txt` with:
- Board metadata (name, team, status, dates)
- Task summary counts (Open / In-Progress / Complete)
- Per-task detail with status icons: `[ ]` Open, `[~]` In-Progress, `[x]` Complete

---

## Assumptions

| Assumption | Rationale |
|---|---|
| SQLite counts as "local file storage" | Single file, zero dependencies, fits the spirit of the requirement |
| Admin is auto-added as a team member | Avoids inconsistent state |
| `board_id` added to `add_task` request | Logically required; base class omitted it |
| `display_name` field on User is stored and returned | Consistent with `create_user` input and `list_users` output |
| `description` on User can be updated via `update_user` | Not blocked by constraints; useful for profile enrichment |
