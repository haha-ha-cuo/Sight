from sqlalchemy.orm import Session
from werkzeug.security import check_password_hash

from module_user import User
from moudles_common.test.workspace_fixture import PASSWORD, WorkspaceTestCase, call


class ModuleUserTests(WorkspaceTestCase):
    def test_password_hash_and_duplicate_username(self):
        with Session(self.app.extensions["sight_engine"]) as db:
            user = db.get(User, self.user_id)
            self.assertNotEqual(user.password_hash, PASSWORD)
            self.assertTrue(check_password_hash(user.password_hash, PASSWORD))
        response = call(
            self.client, "POST", "/api/auth/register", {"username": "ALICE", "password": PASSWORD}
        )
        self.assertEqual(response.status_code, 409)
        self.assertNotIn("password", self.client.get("/api/auth/me").get_data(as_text=True))

    def test_login_logout_and_csrf_rotation(self):
        old_token = self.client.get("/api/auth/me").json["csrf_token"]
        self.assertEqual(call(self.client, "POST", "/api/auth/logout").status_code, 200)
        self.assertIsNone(self.client.get("/api/auth/me").json["user"])
        bad = call(
            self.client, "POST", "/api/auth/login", {"username": "alice", "password": "wrong"}
        )
        self.assertEqual(bad.status_code, 401)
        good = call(
            self.client, "POST", "/api/auth/login", {"username": "alice", "password": PASSWORD}
        )
        self.assertEqual(good.status_code, 200)
        self.assertNotEqual(old_token, good.json["csrf_token"])
        self.assertEqual(
            self.client.post("/api/auth/logout", headers={"X-CSRF-Token": old_token}).status_code,
            403,
        )

    def test_private_endpoints_require_login(self):
        guest = self.app.test_client()
        for path in ("/api/agents", "/api/sources", "/api/conversations", "/api/digests"):
            with self.subTest(path=path):
                self.assertEqual(guest.get(path).status_code, 401)

    def test_mutations_require_csrf(self):
        for path in (
            "/api/agents",
            "/api/sources",
            "/api/conversations",
            "/api/auth/logout",
            "/api/digests",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.post(path, json={"demo": True}).status_code, 403)

    def test_registration_validation(self):
        guest = self.app.test_client()
        for username, password in [
            ("aa", PASSWORD),
            ("invalid name", PASSWORD),
            ("valid", "short"),
            ("valid", 123),
        ]:
            response = call(
                guest, "POST", "/api/auth/register", {"username": username, "password": password}
            )
            self.assertEqual(response.status_code, 400)

    def test_user_isolation_for_all_records(self):
        chat_id = self.new_chat()
        source = call(
            self.client,
            "POST",
            "/api/sources",
            {"name": "私有源", "url": "https://example.com/feed"},
        ).json["source"]
        digest = call(self.client, "POST", "/api/digests", {"demo": True}).json
        bob = self.app.test_client()
        call(bob, "POST", "/api/auth/register", {"username": "bob", "password": PASSWORD})
        for path in (f"/api/conversations/{chat_id}", f"/api/digests/{digest['id']}"):
            self.assertEqual(bob.get(path).status_code, 404)
        for path in (
            f"/api/agents/{self.agent['id']}",
            f"/api/conversations/{chat_id}",
            f"/api/sources/{source['id']}",
            f"/api/digests/{digest['id']}",
        ):
            self.assertEqual(call(bob, "DELETE", path).status_code, 404)
        self.assertEqual(
            call(bob, "POST", "/api/conversations", {"agent_id": self.agent["id"]}).status_code, 404
        )
        self.assertEqual(
            call(
                bob, "POST", "/api/digests", {"demo": True, "agent_id": self.agent["id"]}
            ).status_code,
            404,
        )
        self.assertEqual(bob.get("/api/sources").json["sources"], [])
        self.assertEqual(bob.get("/api/digests").json["digests"], [])
