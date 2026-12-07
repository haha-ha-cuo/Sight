import unittest
from unittest.mock import MagicMock, patch

import pymysql
from flask import Flask

from ..src.controller.health_controller import health_api


class HealthControllerTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.register_blueprint(health_api)
        self.client = app.test_client()

    def test_health_does_not_connect_to_database(self):
        with patch("moudles_common.src.controller.health_controller.get_connection") as connect:
            response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "ok")
        connect.assert_not_called()

    def test_database_health_checks_and_closes_connection(self):
        connection = MagicMock()
        cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
        with patch(
            "moudles_common.src.controller.health_controller.get_connection",
            return_value=connection,
        ):
            response = self.client.get("/api/health/db")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "ok")
        cursor.execute.assert_called_once_with("SELECT 1 AS connected")
        connection.__exit__.assert_called_once()

    def test_database_failure_hides_connection_details(self):
        with patch(
            "moudles_common.src.controller.health_controller.get_connection",
            side_effect=pymysql.OperationalError("private connection details"),
        ):
            response = self.client.get("/api/health/db")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["status"], "error")
        self.assertNotIn("private connection details", response.get_data(as_text=True))
