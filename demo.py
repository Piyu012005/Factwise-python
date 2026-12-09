
import json
import uuid

from bootstrap import initialize

initialize()

from django.utils import timezone

from user import UserAPI
from team import TeamAPI
from project_board import ProjectBoardAPI

def display(title, response):
    """Display a formatted API response."""

    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)

    print(json.dumps(
        json.loads(response),
        indent=4,
        ensure_ascii=False
    ))

def main():

    user_api = UserAPI()
    team_api = TeamAPI()
    board_api = ProjectBoardAPI()

    suffix = uuid.uuid4().hex[:8]

    print("\nFACTWISE TEAM PROJECT PLANNER")
    print("End-to-End Application Demonstration")

    # 1. Create users

    admin_response = user_api.create_user(json.dumps({
        "name": "admin_" + suffix,
        "display_name": "Piyush Bharshing"
    }))

    admin_id = json.loads(admin_response)["id"]

    developer_response = user_api.create_user(json.dumps({
        "name": "developer_" + suffix,
        "display_name": "Rahul Sharma"
    }))

    developer_id = json.loads(developer_response)["id"]

    tester_response = user_api.create_user(json.dumps({
        "name": "tester_" + suffix,
        "display_name": "Amit Patil"
    }))

    tester_id = json.loads(tester_response)["id"]

    display("1. Administrator Created", admin_response)
    display("2. Developer Created", developer_response)
    display("3. Tester Created", tester_response)

    # 2. List and describe users

    display(
        "4. List Users",
        user_api.list_users()
    )

    display(
        "5. Describe Administrator",
        user_api.describe_user(json.dumps({
            "id": admin_id
        }))
    )

    # 3. Update user

    display(
        "6. Update Developer",
        user_api.update_user(json.dumps({
            "id": developer_id,
            "user": {
                "name": "developer_" + suffix,
                "display_name": "Rahul - Developer"
            }
        }))
    )

    # 4. Create team

    team_response = team_api.create_team(json.dumps({
        "name": "Engineering Team " + suffix,
        "description": "Software development project",
        "admin": admin_id
    }))

    team_id = json.loads(team_response)["id"]

    display("7. Team Created", team_response)

    # 5. Add team members

    display(
        "8. Add Team Members",
        team_api.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [developer_id, tester_id]
        }))
    )

    display(
        "9. List Team Members",
        team_api.list_team_users(json.dumps({
            "id": team_id
        }))
    )

    display(
        "10. List Teams",
        team_api.list_teams()
    )

    # 6. Update team

    display(
        "11. Update Team",
        team_api.update_team(json.dumps({
            "id": team_id,
            "team": {
                "name": "Product Engineering " + suffix,
                "description": "Full stack product development",
                "admin": admin_id
            }
        }))
    )

    display(
        "12. Describe Team",
        team_api.describe_team(json.dumps({
            "id": team_id
        }))
    )

    display(
        "13. Developer's Teams",
        user_api.get_user_teams(json.dumps({
            "id": developer_id
        }))
    )

    # 7. Create project board

    board_response = board_api.create_board(json.dumps({
        "name": "Product Development",
        "description": "Develop and test the application",
        "team_id": team_id,
        "creation_time": timezone.now().isoformat()
    }))

    board_id = json.loads(board_response)["id"]

    display("14. Project Board Created", board_response)

    # 8. Create tasks

    task_details = [
        ("Frontend Development", developer_id),
        ("Backend Development", admin_id),
        ("Software Testing", tester_id)
    ]

    task_ids = []

    for title, assigned_user in task_details:

        response = board_api.add_task(json.dumps({
            "board_id": board_id,
            "title": title,
            "description": "Complete " + title,
            "user_id": assigned_user,
            "creation_time": timezone.now().isoformat()
        }))

        task_ids.append(json.loads(response)["id"])

        display("Task Created: " + title, response)

    # 9. List open boards

    display(
        "15. Open Project Boards",
        board_api.list_boards(json.dumps({
            "id": team_id
        }))
    )

    # 10. Update task progress

    board_api.update_task_status(json.dumps({
        "id": task_ids[0],
        "status": "COMPLETE"
    }))

    board_api.update_task_status(json.dumps({
        "id": task_ids[1],
        "status": "IN_PROGRESS"
    }))

    # 11. Verify invalid board closure

    try:
        board_api.close_board(json.dumps({
            "id": board_id
        }))

    except ValueError as error:
        print("\nExpected validation error:")
        print(error)

    else:
        raise AssertionError(
            "Incomplete board was incorrectly closed."
        )

    # 12. Complete all tasks

    for task_id in task_ids:

        board_api.update_task_status(json.dumps({
            "id": task_id,
            "status": "COMPLETE"
        }))

    # 13. Close board

    display(
        "16. Close Completed Board",
        board_api.close_board(json.dumps({
            "id": board_id
        }))
    )

    # 14. Export board

    export_response = board_api.export_board(json.dumps({
        "id": board_id
    }))

    display("17. Export Board Report", export_response)

    # 15. Remove team member

    display(
        "18. Remove Team Member",
        team_api.remove_users_from_team(json.dumps({
            "id": team_id,
            "users": [tester_id]
        }))
    )

    display(
        "Final Team Members",
        team_api.list_team_users(json.dumps({
            "id": team_id
        }))
    )

    display(
        "Final Open Board List",
        board_api.list_boards(json.dumps({
            "id": team_id
        }))
    )

    print("\n" + "=" * 65)
    print("DEMONSTRATION COMPLETED SUCCESSFULLY")
    print("=" * 65)

    print("All 18 API methods demonstrated.")

    print(
        "Generated report:",
        "out/" + json.loads(export_response)["out_file"]
    )

if __name__ == "__main__":
    main()