# Team Project Planner

A modular, Django-based backend application developed for the FactWise coding assessment. The application provides 18 APIs for managing users, teams, project boards and tasks, with persistent local storage using SQLite.

## 1. Features

- User management and profile updates.
- Team administration and membership management.
- Project board creation and task assignment.
- Task status tracking and controlled board closure.
- Exportable project reports with completion statistics.
- JSON-based API communication and input validation.
- Persistent local storage with relational integrity.
- Automated unit and integration testing.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Django | Application framework, ORM and testing |
| SQLite | Local file-based persistence |
| JSON | API input and output format |
| UUID | Unique resource identification |
| Git | Version control |

## 3. Project Structure

| File / Directory | Description |
|---|---|
| `config/` | Django project configuration |
| `planner/models.py` | User, Team, Board and Task database models |
| `planner/validators.py` | Reusable input validation functions |
| `planner/migrations/` | Database schema migrations |
| `planner/admin.py` | Developer administration interface |
| `planner/test_users.py` | User management tests |
| `planner/test_teams.py` | Team management tests |
| `planner/test_boards.py` | Board and task management tests |
| `planner/test_integration.py` | End-to-end integration tests |
| `user_base.py` | Provided abstract user class |
| `team_base.py` | Provided abstract team class |
| `project_board_base.py` | Provided abstract board class |
| `user.py` | Concrete user API implementation |
| `team.py` | Concrete team API implementation |
| `project_board.py` | Concrete board and task API implementation |
| `db/` | Local database storage |
| `out/` | Generated project board reports |
| `bootstrap.py` | Standalone Django initialization |
| `demo.py` | Complete API demonstration |
| `manage.py` | Django management utility |
| `requirements.txt` | Project dependencies |
| `.gitignore` | Version control exclusion rules |
| `ProblemStatement.md` | Original assessment requirements |
| `README.md` | Project documentation |

## 4. Installation and Execution

### Prerequisites

- Python 3.10 or later, compatible with the specified Django version.
- pip

### Step 1 — Create a virtual environment

```bash
python -m venv venv
```

### Step 2 — Activate the virtual environment

Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
source venv/bin/activate
```

### Step 3 — Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4 — Initialize the database

```bash
python manage.py migrate
```

The database is created automatically inside `db/planner.sqlite3`.

### Step 5 — Run the application demonstration

```bash
python demo.py
```

The demonstration executes all 18 API methods and illustrates the complete project lifecycle, from user creation to board closure and report generation.

API responses are displayed in the terminal, while generated reports are saved in the `out/` directory.

## 5. API Reference

All concrete API classes extend their respective provided abstract base classes. Requests and responses use JSON strings, and invalid inputs raise exceptions.

### 5.1 User Management — UserAPI

| Method | Description |
|---|---|
| `create_user()` | Creates a user with a unique username |
| `list_users()` | Retrieves all registered users |
| `describe_user()` | Retrieves details of a specific user |
| `update_user()` | Updates the user's display name |
| `get_user_teams()` | Retrieves teams associated with a user |

### 5.2 Team Management — TeamAPI

| Method | Description |
|---|---|
| `create_team()` | Creates a team with an administrator |
| `list_teams()` | Retrieves all teams |
| `describe_team()` | Retrieves details of a specific team |
| `update_team()` | Updates team information and administrator |
| `add_users_to_team()` | Adds users to a team |
| `remove_users_from_team()` | Removes users from a team |
| `list_team_users()` | Retrieves members of a team |

### 5.3 Board and Task Management — ProjectBoardAPI

| Method | Description |
|---|---|
| `create_board()` | Creates a project board for a team |
| `close_board()` | Closes a board when all tasks are complete |
| `add_task()` | Creates and assigns a task |
| `update_task_status()` | Updates the status of a task |
| `list_boards()` | Retrieves open boards belonging to a team |
| `export_board()` | Generates a human-readable board report |

### Example API Usage

```python
import json

from bootstrap import initialize

initialize()

from user import UserAPI

api = UserAPI()

response = api.create_user(json.dumps({
    "name": "john",
    "display_name": "John Smith"
}))

user_id = json.loads(response)["id"]

print(api.describe_user(json.dumps({
    "id": user_id
})))
```

Database migrations must be applied before executing the APIs. Use a unique username for each new user.

## 6. Architecture

```text
API Consumer
     |
     v
Concrete API Implementations
(UserAPI, TeamAPI, ProjectBoardAPI)
     |
     v
Validation and Business Logic
     |
     v
Django ORM and Models
     |
     v
SQLite Database
(db/planner.sqlite3)
```

The application separates API contracts, business logic, validation and persistence. API consumers interact with the concrete classes without directly accessing the underlying database.

## 7. Design Decisions and Rationale

| Design Choice | Rationale |
|---|---|
| Django | Satisfies the framework requirement and provides ORM, migrations, transactions and testing support. |
| SQLite | Provides local file-based persistence without requiring an external database server. |
| Abstract base classes | Preserves the supplied API contracts and separates interfaces from implementations. |
| Modular implementation | Separates user, team and board operations for maintainability and readability. |
| Centralized validation | Reduces code duplication and ensures consistent input validation. |
| UUID identifiers | Provides unique identifiers for application resources. |
| Database constraints | Prevents duplicate records and maintains relational integrity. |
| Atomic transactions | Reduces the risk of partially completed database operations. |
| Optimized ORM queries | Uses bulk retrieval, existence checks and related-object loading to reduce unnecessary queries. |
| TXT report generation | Provides portable, readable reports without additional dependencies. |

## 8. Assumptions

The following assumptions address behavior not explicitly specified in the provided API contracts.

| Assumption | Rationale |
|---|---|
| `add_task()` accepts an additional `board_id` field. | Identifies the board to which a task belongs. |
| User description represents the display name. | The user creation contract does not define a separate description field. |
| Unspecified successful responses return `{}`. | Maintains consistent JSON output. |
| Administrators are automatically included as team members and cannot be removed while serving as administrator. | Maintains consistent team administration. |
| A new administrator becomes a member; the previous administrator remains a regular member. | Preserves existing membership relationships. |
| Duplicate user IDs within membership requests are rejected. | Prevents ambiguous or redundant operations. |
| Adding existing members or removing non-members has no additional effect. | Supports safe repeated membership operations. |
| Tasks can only be assigned to members of the corresponding team. | Ensures valid task ownership. |
| Existing task assignments remain after membership removal. | Preserves historical task information. |
| Closed boards cannot accept new tasks or task status updates. | Preserves completed project records. |
| Empty boards may be closed; repeated closure preserves the original closing timestamp. | Ensures consistent board lifecycle behavior. |
| Timestamps use ISO 8601, with timezone-independent input interpreted as UTC. | Ensures consistent timestamp handling. |
| Names and titles cannot be blank; descriptions may be empty. | Maintains meaningful resource identification. |
| Re-exporting a board replaces its previous report. | Avoids unnecessary duplicate report files. |

## 9. Testing and Validation

Run the complete test suite:

```bash
python manage.py test planner -v 2
```

### Test Results

| Test Category | Total | Passed | Failed |
|---|---:|---:|---:|
| User Management | 19 | 19 | 0 |
| Team Management | 27 | 27 | 0 |
| Board and Task Management | 31 | 31 | 0 |
| Integration Testing | 5 | 5 | 0 |
| **Total** | **82** | **82** | **0** |

**Result: All 82 automated tests passed successfully.**

The tests cover valid operations, malformed JSON, missing fields, duplicate records, invalid identifiers, length constraints, membership restrictions, task assignment, board closure and report generation.

Django uses an isolated test database to prevent modifications to application data during testing.

## 10. Persistence and Output

| Location | Purpose |
|---|---|
| `db/planner.sqlite3` | Persistent application data |
| `out/board_<id>.txt` | Exported project board report |
| Terminal | JSON responses and test results |

The SQLite database stores all application data locally. Database operations are abstracted through Django ORM and the concrete API implementations.

Database files, generated reports, virtual environments and Python caches are excluded from version control and the submission archive. Database migrations and dependency declarations are included for reproducible setup.

## 11. Limitations and Future Scope

The application is designed for local, API-based project management. Authentication, HTTP endpoints and a custom frontend are outside the assessment scope.

Potential future enhancements include improved concurrent-write handling, PostgreSQL integration, pagination, authentication and a web-based interface.

---

## Author

**Piyush Vijay Bharshing**

B.E. Computer Engineering  
Rajiv Gandhi Institute of Technology, Mumbai

Developed for the FactWise Python Coding Assessment.
:::