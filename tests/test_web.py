"""Verify that submitted preferences reach the real recommendation algorithm."""

import unittest

from careroute.web import create_app


class WebTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.testing = True
        self.client = self.app.test_client()
        self.form = {"origin": "H", "service": "Primary care", "plan": "Community Plan", "budget": "50"}

    def test_home_page_runs_real_default_search(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'id="recommended-name">Riverside Clinic', response.data)
        self.assertIn(b'id="recommended-distance">5 mi', response.data)

    def test_post_recalculates(self):
        self.form["budget"] = "30"
        response = self.client.post("/", data=self.form)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'id="recommended-name">Community Clinic', response.data)

    def test_no_match_view(self):
        self.form["budget"] = "15"
        response = self.client.post("/", data=self.form)
        self.assertIn(b"No qualifying clinic", response.data)
        self.assertNotIn(b'id="recommended-name"', response.data)

    def test_invalid_budget(self):
        self.form["budget"] = "nan"
        response = self.client.post("/", data=self.form)
        self.assertEqual(response.status_code, 400)
        self.assertIn(b'role="alert"', response.data)

    def test_forged_location(self):
        self.form["origin"] = "missing"
        self.assertEqual(self.client.post("/", data=self.form).status_code, 400)

    def test_missing_fields(self):
        self.assertEqual(self.client.post("/", data={}).status_code, 400)

    def test_html_input_is_escaped(self):
        self.form["budget"] = '<script>alert("x")</script>'
        response = self.client.post("/", data=self.form)
        self.assertNotIn(b'<script>alert("x")</script>', response.data)

    def test_stylesheet_loads(self):
        with self.client.get("/static/style.css") as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn("text/css", response.content_type)


if __name__ == "__main__":
    unittest.main()
