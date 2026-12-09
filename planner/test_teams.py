
import json
import uuid

from django.test import TestCase

from user import UserAPI
from team import TeamAPI
from planner.models import Team, User

class TeamAPITestCase(TestCase):

    def setUp(self):

        self.user_api = UserAPI()
        self.team_api = TeamAPI()

        self.admin_id = self.create_user(
            "admin", "Administrator"
        )

        self.user1_id = self.create_user(
            "rahul", "Rahul Sharma"
        )

        self.user2_id = self.create_user(
            "amit", "Amit Patil"
        )

    def create_user(self, name, display_name):

        response = self.user_api.create_user(
            json.dumps({
                "name": name,
                "display_name": display_name
            })
        )

        return json.loads(response)["id"]

    def create_team(self, name="Development Team"):

        response = self.team_api.create_team(
            json.dumps({
                "name": name,
                "description": "Software Development",
                "admin": self.admin_id
            })
        )

        return json.loads(response)["id"]

    def test_create_team(self):

        team_id = self.create_team()

        self.assertTrue(
            Team.objects.filter(id=team_id).exists()
        )

    def test_admin_is_team_member(self):

        team_id = self.create_team()

        team = Team.objects.get(id=team_id)

        self.assertTrue(
            team.members.filter(
                id=self.admin_id
            ).exists()
        )

    def test_duplicate_team_name(self):

        self.create_team()

        with self.assertRaises(ValueError):
            self.create_team()

    def test_team_name_length(self):

        with self.assertRaises(ValueError):
            self.create_team("a" * 65)

    def test_team_description_length(self):

        with self.assertRaises(ValueError):

            self.team_api.create_team(json.dumps({
                "name": "Test Team",
                "description": "a" * 129,
                "admin": self.admin_id
            }))

    def test_invalid_admin(self):

        with self.assertRaises(ValueError):

            self.team_api.create_team(json.dumps({
                "name": "Test Team",
                "description": "Test",
                "admin": "invalid-id"
            }))

    def test_nonexistent_admin(self):

        with self.assertRaises(ValueError):

            self.team_api.create_team(json.dumps({
                "name": "Test Team",
                "description": "Test",
                "admin": str(uuid.uuid4())
            }))

    def test_invalid_json(self):

        with self.assertRaises(ValueError):
            self.team_api.create_team("invalid json")

    def test_empty_team_list(self):

        result = json.loads(
            self.team_api.list_teams()
        )

        self.assertEqual(result, [])

    def test_list_teams(self):

        self.create_team()

        result = json.loads(
            self.team_api.list_teams()
        )

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["name"], "Development Team"
        )

    def test_describe_team(self):

        team_id = self.create_team()

        result = json.loads(
            self.team_api.describe_team(json.dumps({
                "id": team_id
            }))
        )

        self.assertEqual(
            result["admin"], self.admin_id
        )

        self.assertEqual(
            result["description"],
            "Software Development"
        )

    def test_nonexistent_team(self):

        with self.assertRaises(ValueError):

            self.team_api.describe_team(json.dumps({
                "id": str(uuid.uuid4())
            }))

    def test_update_team(self):

        team_id = self.create_team()

        self.team_api.update_team(json.dumps({
            "id": team_id,
            "team": {
                "name": "Engineering Team",
                "description": "Updated description",
                "admin": self.admin_id
            }
        }))

        team = Team.objects.get(id=team_id)

        self.assertEqual(
            team.name, "Engineering Team"
        )

    def test_update_with_same_name(self):

        team_id = self.create_team()

        self.team_api.update_team(json.dumps({
            "id": team_id,
            "team": {
                "name": "Development Team",
                "description": "Updated description",
                "admin": self.admin_id
            }
        }))

        team = Team.objects.get(id=team_id)

        self.assertEqual(
            team.description, "Updated description"
        )

    def test_update_duplicate_team_name(self):

        team_id = self.create_team("Team One")

        self.create_team("Team Two")

        with self.assertRaises(ValueError):

            self.team_api.update_team(json.dumps({
                "id": team_id,
                "team": {
                    "name": "Team Two",
                    "description": "Test",
                    "admin": self.admin_id
                }
            }))

    def test_change_team_admin(self):

        team_id = self.create_team()

        self.team_api.update_team(json.dumps({
            "id": team_id,
            "team": {
                "name": "Development Team",
                "description": "New administrator",
                "admin": self.user1_id
            }
        }))

        team = Team.objects.get(id=team_id)

        self.assertEqual(
            str(team.admin_id), self.user1_id
        )

        self.assertTrue(
            team.members.filter(
                id=self.user1_id
            ).exists()
        )

    def test_add_users_to_team(self):

        team_id = self.create_team()

        self.team_api.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [
                self.user1_id,
                self.user2_id
            ]
        }))

        team = Team.objects.get(id=team_id)

        self.assertEqual(team.members.count(), 3)

    def test_add_existing_member(self):

        team_id = self.create_team()

        request = json.dumps({
            "id": team_id,
            "users": [self.user1_id]
        })

        self.team_api.add_users_to_team(request)
        self.team_api.add_users_to_team(request)

        team = Team.objects.get(id=team_id)

        self.assertEqual(team.members.count(), 2)

    def test_add_more_than_50_users(self):

        team_id = self.create_team()

        with self.assertRaises(ValueError):

            self.team_api.add_users_to_team(json.dumps({
                "id": team_id,
                "users": [self.user1_id] * 51
            }))

    def test_add_exactly_50_users(self):

        team_id = self.create_team()

        users = [
            User(
                name=f"member_{i}",
                display_name=f"Member {i}"
            )
            for i in range(50)
        ]

        User.objects.bulk_create(users)

        self.team_api.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [str(user.id) for user in users]
        }))

        team = Team.objects.get(id=team_id)

        self.assertEqual(team.members.count(), 51)

    def test_add_nonexistent_user(self):

        team_id = self.create_team()

        with self.assertRaises(ValueError):

            self.team_api.add_users_to_team(json.dumps({
                "id": team_id,
                "users": [
                    self.user1_id,
                    str(uuid.uuid4())
                ]
            }))

        team = Team.objects.get(id=team_id)

        # No partial addition should occur.
        self.assertEqual(team.members.count(), 1)

    def test_duplicate_user_ids(self):

        team_id = self.create_team()

        with self.assertRaises(ValueError):

            self.team_api.add_users_to_team(json.dumps({
                "id": team_id,
                "users": [
                    self.user1_id,
                    self.user1_id
                ]
            }))

    def test_remove_users_from_team(self):

        team_id = self.create_team()

        self.team_api.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [self.user1_id]
        }))

        self.team_api.remove_users_from_team(json.dumps({
            "id": team_id,
            "users": [self.user1_id]
        }))

        team = Team.objects.get(id=team_id)

        self.assertEqual(team.members.count(), 1)

        # Removing membership must not delete the user.
        self.assertTrue(
            User.objects.filter(
                id=self.user1_id
            ).exists()
        )

    def test_remove_admin(self):

        team_id = self.create_team()

        with self.assertRaises(ValueError):

            self.team_api.remove_users_from_team(
                json.dumps({
                    "id": team_id,
                    "users": [self.admin_id]
                })
            )

    def test_remove_more_than_50_users(self):

        team_id = self.create_team()

        with self.assertRaises(ValueError):

            self.team_api.remove_users_from_team(
                json.dumps({
                    "id": team_id,
                    "users": [self.user1_id] * 51
                })
            )

    def test_list_team_users(self):

        team_id = self.create_team()

        self.team_api.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [self.user1_id]
        }))

        result = json.loads(
            self.team_api.list_team_users(json.dumps({
                "id": team_id
            }))
        )

        self.assertEqual(len(result), 2)

        self.assertEqual(
            set(result[0].keys()),
            {"id", "name", "display_name"}
        )

    def test_user_team_integration(self):

        team_id = self.create_team()

        self.team_api.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [self.user1_id]
        }))

        result = json.loads(
            self.user_api.get_user_teams(json.dumps({
                "id": self.user1_id
            }))
        )

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["name"], "Development Team"
        )