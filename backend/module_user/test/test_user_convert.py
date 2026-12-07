import unittest

from .. import User, user_to_vo


class UserConvertTests(unittest.TestCase):
    def test_public_fields_exclude_credentials_and_orm_state(self):
        user = User(id="user", username="alice", password_hash="private-hash")
        user.internal_token = "private-token"
        self.assertEqual(user_to_vo(user), {"id": "user", "username": "alice"})
