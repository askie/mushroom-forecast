import io
import json
import pathlib
import sys
import unittest
from unittest import mock

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import web_agent  # noqa: E402


SAMPLE_HTML = """<!doctype html>
<html lang="en">
<head>
  <title>Portland, Oregon Mushroom Forecast | Mushroom Forecast</title>
  <meta name="description" content="Daily mushroom foraging index for Portland, Oregon." />
  <link rel="canonical" href="https://mushroom-forecast.com/us/oregon/portland/" />
  <script type="application/ld+json">
    {"@context":"https://schema.org","@type":"Dataset","name":"Portland Mushroom Forecast"}
  </script>
</head>
<body>
  <h1>Portland Mushroom Forecast</h1>
  <h2>Today Index: 78</h2>
  <p>Good moisture after recent rain.</p>
  <script>console.log("ignore me");</script>
</body>
</html>
"""

SAMPLE_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://mushroom-forecast.com/us/oregon/portland/</loc></url>
  <url><loc>https://mushroom-forecast.com/us/washington/seattle/</loc></url>
  <url><loc>https://mushroom-forecast.com/eu/de/bayern/</loc></url>
</urlset>
"""


class WebAgentTests(unittest.TestCase):
    def test_resolve_base_url_markets(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertEqual(web_agent.resolve_base_url("global", None), "https://mushroom-forecast.com")
            self.assertEqual(web_agent.resolve_base_url("cn", None), "https://mushroom-forecast.com")
            self.assertEqual(
                web_agent.resolve_base_url("global", "https://example.com/"),
                "https://example.com",
            )

    def test_normalize_market_path_cn(self):
        self.assertEqual(web_agent.normalize_market_path("cn", "/"), "/cn/")
        self.assertEqual(web_agent.normalize_market_path("cn", "/yunnan/dali/"), "/cn/yunnan/dali/")
        self.assertEqual(web_agent.normalize_market_path("cn", "/cn/yunnan/dali/"), "/cn/yunnan/dali/")
        self.assertEqual(web_agent.normalize_market_path("global", "/us/oregon/portland/"), "/us/oregon/portland/")

    def test_normalize_base_url_rejects_invalid(self):
        with self.assertRaises(web_agent.WebAgentError):
            web_agent.normalize_base_url("ftp://example.com")
        with self.assertRaises(web_agent.WebAgentError):
            web_agent.normalize_base_url("https://user:pass@example.com")

    def test_parse_forecast_html(self):
        parsed = web_agent.parse_forecast_html(
            "https://mushroom-forecast.com/us/oregon/portland/", SAMPLE_HTML
        )
        self.assertEqual(parsed["title"], "Portland, Oregon Mushroom Forecast | Mushroom Forecast")
        self.assertEqual(parsed["description"], "Daily mushroom foraging index for Portland, Oregon.")
        self.assertEqual(parsed["headings"], ["Portland Mushroom Forecast", "Today Index: 78"])
        self.assertEqual(len(parsed["jsonLd"]), 1)
        self.assertEqual(parsed["jsonLd"][0]["name"], "Portland Mushroom Forecast")
        self.assertNotIn("ignore me", parsed["excerpt"])

    def test_parse_sitemap_urls_with_query(self):
        urls = web_agent.parse_sitemap_urls(SAMPLE_SITEMAP, query="portland", limit=10)
        self.assertEqual(urls, ["https://mushroom-forecast.com/us/oregon/portland/"])

    def test_cli_page_command_outputs_json(self):
        fake_resp = (200, "text/html; charset=utf-8", SAMPLE_HTML)
        stdout = io.StringIO()
        with mock.patch.object(web_agent, "fetch_text", return_value=fake_resp):
            with mock.patch("sys.stdout", stdout):
                code = web_agent.main(["page", "/us/oregon/portland/"])
        self.assertEqual(code, 0)
        payload = json.loads(stdout.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["status"], 200)
        self.assertIn("Portland", payload["title"])


if __name__ == "__main__":
    unittest.main()
