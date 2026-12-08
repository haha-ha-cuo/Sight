from moudles_common.test.workspace_fixture import WorkspaceTestCase, call


class ModuleSourceTests(WorkspaceTestCase):
    def test_update_preserves_source_on_duplicate_url(self):
        first = {"name": "第一订阅", "url": "https://example.com/first"}
        second = {"name": "第二订阅", "url": "https://example.com/second"}
        source_id = call(self.client, "POST", "/api/source", first).json["source"]["id"]
        call(self.client, "POST", "/api/source", second)
        path = f"/api/source/{source_id}"
        self.assertEqual(call(self.client, "PUT", path, second).status_code, 409)
        self.assertEqual(self.client.get("/api/source").json["sources"][0]["name"], first["name"])
        update = {"name": "新名称", "url": "https://example.com/new#top"}
        response = call(self.client, "PUT", path, update)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json["source"],
            {"id": source_id, "name": "新名称", "url": "https://example.com/new"},
        )

    def test_source_normalization_and_duplicate(self):
        source = {"name": "我的订阅", "url": "https://example.com/feed#top"}
        response = call(self.client, "POST", "/api/source", source)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["source"]["url"], "https://example.com/feed")
        self.assertEqual(call(self.client, "POST", "/api/source", source).status_code, 409)
        self.assertEqual(
            call(
                self.client, "POST", "/api/source", {"name": "bad", "url": "javascript:alert(1)"}
            ).status_code,
            400,
        )
        id = response.json["source"]["id"]
        self.assertEqual(call(self.client, "DELETE", f"/api/source/{id}").status_code, 204)
        self.assertEqual(self.client.get("/api/source").json["sources"], [])
