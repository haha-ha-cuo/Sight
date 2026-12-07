from moudles_common.test.workspace_fixture import WorkspaceTestCase, call


class ModuleSourceTests(WorkspaceTestCase):
    def test_source_normalization_and_duplicate(self):
        source = {"name": "我的订阅", "url": "https://example.com/feed#top"}
        response = call(self.client, "POST", "/api/sources", source)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["source"]["url"], "https://example.com/feed")
        self.assertEqual(call(self.client, "POST", "/api/sources", source).status_code, 409)
        self.assertEqual(
            call(
                self.client, "POST", "/api/sources", {"name": "bad", "url": "javascript:alert(1)"}
            ).status_code,
            400,
        )
        id = response.json["source"]["id"]
        self.assertEqual(call(self.client, "DELETE", f"/api/sources/{id}").status_code, 204)
        self.assertEqual(self.client.get("/api/sources").json["sources"], [])
