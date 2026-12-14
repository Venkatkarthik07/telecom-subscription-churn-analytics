"""Tests for the Telecom Churn Analytics Flask web interface and API."""

from __future__ import annotations

import unittest

from app import create_app


class TestTelecomWebApp(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app()
        self.client = self.app.test_client()

    def test_index_renders(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Telecom Subscription", res.data)

    def test_api_kpis_filtering(self) -> None:
        all_res = self.client.get("/api/kpis")
        self.assertEqual(all_res.status_code, 200)
        all_data = all_res.get_json()
        self.assertEqual(all_data["kpis"]["total_subscribers"], 2500)

        filtered_res = self.client.get("/api/kpis?contract_type=Month-to-Month&plan_tier=Basic")
        self.assertEqual(filtered_res.status_code, 200)
        filtered_data = filtered_res.get_json()
        self.assertGreater(filtered_data["kpis"]["total_subscribers"], 0)
        self.assertLess(filtered_data["kpis"]["total_subscribers"], 2500)


if __name__ == "__main__":
    unittest.main()
