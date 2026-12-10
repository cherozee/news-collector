import unittest
from unittest.mock import MagicMock, patch

from news_collector.sources.inquirer import InquirerSource
from news_collector.sources.philstar import PhilstarSource
from news_collector.sources.manilatimes import ManilaTimesSource


MOCK_RSS_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test News Feed</title>
    <item>
      <title>Championship Finals Game Recounted</title>
      <link>https://example.com/sports/championship-finals</link>
      <pubDate>Thu, 19 Nov 2026 12:00:00 +0800</pubDate>
      <description>Exciting game recap.</description>
    </item>
  </channel>
</rss>
"""

MOCK_INQUIRER_HTML = """
<!DOCTYPE html>
<html>
<head><title>Championship Finals Game Recounted</title></head>
<body>
  <header><nav>Nav links</nav></header>
  <div id="article_content">
    <p>The visiting team established an early lead in the first quarter.</p>
    <p>Article continues after this advertisement</p>
    <div class="inq-ad">Fake banner ad</div>
    <p>By halftime, their advantage expanded to twelve points.</p>
    <p>READ NEXT: More tournament highlights</p>
    <p>The closing minutes proved decisive as the defense stood firm.</p>
  </div>
  <footer>Footer notes</footer>
</body>
</html>
"""

MOCK_PHILSTAR_HTML = """
<!DOCTYPE html>
<html>
<head><title>Global Trade Pact Signed</title></head>
<body>
  <div class="article__writeup">
    <p>Delegates from Switzerland and Norway completed comprehensive negotiations.</p>
    <div class="ad-container">Buy stuff</div>
    <p>Article continues after this advertisement</p>
    <p>The treaty lowers tariffs on precision machinery and green technologies.</p>
  </div>
</body>
</html>
"""

MOCK_MANILATIMES_HTML = """
<!DOCTYPE html>
<html>
<head><title>Central Bank Forecasts Stability</title></head>
<body>
  <div class="article-body">
    <p>Financial authorities presented an updated economic outlook on Thursday.</p>
    <p>Article continues after this advertisement</p>
    <p>Monetary policies are expected to cushion against international headwinds.</p>
  </div>
</body>
</html>
"""


class TestSources(unittest.TestCase):

    def test_inquirer_content_extraction(self):
        source = InquirerSource()
        paras = source.extract_article_content(MOCK_INQUIRER_HTML)
        self.assertEqual(len(paras), 3)
        self.assertIn("The visiting team established an early lead in the first quarter.", paras)
        self.assertIn("By halftime, their advantage expanded to twelve points.", paras)
        self.assertIn("The closing minutes proved decisive as the defense stood firm.", paras)
        # Ensure ad text and boilerplate are absent
        for p in paras:
            self.assertNotIn("Article continues after this advertisement", p)
            self.assertNotIn("READ NEXT", p)

    def test_philstar_content_extraction(self):
        source = PhilstarSource()
        paras = source.extract_article_content(MOCK_PHILSTAR_HTML)
        self.assertEqual(len(paras), 2)
        for p in paras:
            self.assertNotIn("Article continues after this advertisement", p)
            self.assertNotIn("Buy stuff", p)

    def test_manilatimes_content_extraction(self):
        source = ManilaTimesSource()
        paras = source.extract_article_content(MOCK_MANILATIMES_HTML)
        self.assertEqual(len(paras), 2)
        for p in paras:
            self.assertNotIn("Article continues after this advertisement", p)

    def test_fetch_rss_items(self):
        source = InquirerSource()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = MOCK_RSS_XML

        with patch.object(source.session, "get", return_value=mock_resp):
            items = source.fetch_rss_items("https://example.com/feed")
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["title"], "Championship Finals Game Recounted")
            self.assertEqual(items[0]["url"], "https://example.com/sports/championship-finals")
            self.assertIsNotNone(items[0]["published_at"])


if __name__ == "__main__":
    unittest.main()
