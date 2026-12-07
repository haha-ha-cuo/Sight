from sqlalchemy import func, select
from sqlalchemy.orm import Session

from module_digest import DigestRecord
from moudles_common.test.workspace_fixture import WorkspaceTestCase, call


class ModuleDigestTests(WorkspaceTestCase):
    def test_digest_saved_for_user_and_guest_stays_stateless(self):
        response = call(
            self.client,
            "POST",
            "/api/digests",
            {"demo": True, "limit": 2, "agent_id": self.agent["id"]},
        )
        self.assertEqual(response.status_code, 200)
        id = response.json["id"]
        self.assertEqual(self.client.get(f"/api/digests/{id}").json, response.json)
        self.assertEqual(self.client.get("/api/digests").json["digests"][0]["count"], 2)
        guest = self.app.test_client().post("/api/digests", json={"demo": True})
        self.assertEqual(guest.status_code, 200)
        self.assertNotIn("id", guest.json)
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(DigestRecord)), 1)
