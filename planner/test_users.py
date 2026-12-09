
import json
import uuid

from django.test import TestCase

from user import UserAPI
from planner.models import User, Team

class UserAPITestCase(TestCase):

    def setUp(self):
        self.api = UserAPI()

    def create_sample_user(self):
        response = self.api.create_user(json.dumps({
            "name": "piyush",
            "display_name": "Piyush Bharshing"
        }))

        return json.loads(response)["id"]

    def test_create_user(self):
        user_id = self.create_sample_user()

        self.assertTrue(
            User.objects.filter(id=user_id).exists()
        )

    def test_duplicate_username(self):
        self.create_sample_user()

        with self.assertRaises(ValueError):
            self.create_sample_user()

    def test_username_length(self):
        with self.assertRaises(ValueError):
            self.api.create_user(json.dumps({
                "name": "a" * 65,
                "display_name": "Test User"
            }))

    def test_display_name_length(self):
        with self.assertRaises(ValueError):
            self.api.create_user(json.dumps({
                "name": "test",
                "display_name": "a" * 65
            }))

    def test_missing_field(self):
        with self.assertRaises(ValueError):
            self.api.create_user(json.dumps({
                "name": "test"
            }))

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            self.api.create_user("invalid json")

    def test_invalid_field_type(self):
        with self.assertRaises(ValueError):
            self.api.create_user(json.dumps({
                "name": 123,
                "display_name": "Test User"
            }))

    def test_empty_username(self):
        with self.assertRaises(ValueError):
            self.api.create_user(json.dumps({
                "name": "",
                "display_name": "Test User"
            }))

    def test_list_users(self):
        self.create_sample_user()

        users = json.loads(self.api.list_users())

        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["name"], "piyush")

    def test_empty_user_list(self):
        self.assertEqual(
            json.loads(self.api.list_users()), []
        )

    def test_describe_user(self):
        user_id = self.create_sample_user()

        result = json.loads(
            self.api.describe_user(json.dumps({
                "id": user_id
            }))
        )

        self.assertEqual(result["name"], "piyush")

        self.assertEqual(
            result["description"],
            "Piyush Bharshing"
        )

    def test_invalid_user_id(self):
        with self.assertRaises(ValueError):
            self.api.describe_user(json.dumps({
                "id": "invalid-id"
            }))

    def test_nonexistent_user(self):
        with self.assertRaises(ValueError):
            self.api.describe_user(json.dumps({
                "id": str(uuid.uuid4())
            }))

    def test_update_display_name(self):
        user_id = self.create_sample_user()

        self.api.update_user(json.dumps({
            "id": user_id,
            "user": {
                "name": "piyush",
                "display_name": "Updated Name"
            }
        }))

        user = User.objects.get(id=user_id)

        self.assertEqual(
            user.display_name, "Updated Name"
        )

    def test_username_cannot_be_updated(self):
        user_id = self.create_sample_user()

        with self.assertRaises(ValueError):
            self.api.update_user(json.dumps({
                "id": user_id,
                "user": {
                    "name": "changed_username",
                    "display_name": "Test User"
                }
            }))

    def test_update_display_name_limit(self):
        user_id = self.create_sample_user()

        with self.assertRaises(ValueError):
            self.api.update_user(json.dumps({
                "id": user_id,
                "user": {
                    "name": "piyush",
                    "display_name": "a" * 129
                }
            }))

    def test_update_display_name_boundary(self):
        user_id = self.create_sample_user()

        self.api.update_user(json.dumps({
            "id": user_id,
            "user": {
                "name": "piyush",
                "display_name": "a" * 128
            }
        }))

        user = User.objects.get(id=user_id)

        self.assertEqual(len(user.display_name), 128)

    def test_get_user_teams_empty(self):
        user_id = self.create_sample_user()

        result = json.loads(
            self.api.get_user_teams(json.dumps({
                "id": user_id
            }))
        )

        self.assertEqual(result, [])

    def test_get_user_teams_with_membership(self):
        user_id = self.create_sample_user()

        user = User.objects.get(id=user_id)

        team = Team.objects.create(
            name="Development Team",
            description="Software Development",
            admin=user
        )

        team.members.add(user)

        result = json.loads(
            self.api.get_user_teams(json.dumps({
                "id": user_id
            }))
        )

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["name"], "Development Team"
        )