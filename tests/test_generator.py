from datetime import date, datetime
import os
import tempfile
import unittest

from news_collector.generator import generate_site
from news_collector.models import Article
from news_collector.pipeline import PHILIPPINES_TZ


class TestGenerator(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_dir = self.temp_dir.name
        self.now = datetime(2026, 11, 19, 10, 0, tzinfo=PHILIPPINES_TZ)

        # Build 5 sports, 2 world, 5 general articles
        self.sports = [
            Article(
                title=f"Sports Championship Game {i}",
                url=f"https://example.com/sports/{i}",
                publication="Inquirer.net",
                category="sports",
                published_at=self.now,
                content_text="This is paragraph one of the sports article.\n\nThis is paragraph two.",
                word_count=500 + i * 20,
            )
            for i in range(1, 6)
        ]
        self.world = [
            Article(
                title=f"Global Summit Accord {i}",
                url=f"https://example.com/world/{i}",
                publication="Philstar.com",
                category="world",
                published_at=self.now,
                content_text="European leaders agreed on new terms today.",
                word_count=600 + i * 30,
            )
            for i in range(1, 3)
        ]
        self.general = [
            Article(
                title=f"Economic Growth Report {i}",
                url=f"https://example.com/general/{i}",
                publication="The Manila Times",
                category="general",
                published_at=self.now,
                content_text="The latest fiscal figures indicate steady industrial output.",
                word_count=450 + i * 15,
            )
            for i in range(1, 6)
        ]
        self.curated = {
            "sports": self.sports,
            "world": self.world,
            "general": self.general,
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_generates_all_expected_files(self):
        created = generate_site(self.curated, self.output_dir, target_date=date(2026, 11, 19))
        self.assertEqual(len(created), 13)  # 12 articles + 1 index.html

        # Verify index.html exists
        index_path = os.path.join(self.output_dir, "index.html")
        self.assertTrue(os.path.exists(index_path))
        with open(index_path, "r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("Daily News Digest", content)
            self.assertIn("Sports Headlines &amp; Action (Top 5 Longest)", content)
            self.assertIn("World News (No Philippine Ties - Top 2 Longest)", content)
            self.assertIn("Headlines &amp; General News (Top 5 Longest)", content)
            self.assertIn("sports_01.html", content)
            self.assertIn("world_01.html", content)
            self.assertIn("general_01.html", content)

    def test_navigation_chain(self):
        generate_site(self.curated, self.output_dir, target_date=date(2026, 11, 19))

        # Check first article (sports_01.html)
        first_path = os.path.join(self.output_dir, "sports_01.html")
        with open(first_path, "r", encoding="utf-8") as f:
            first_content = f.read()
            self.assertIn("nav-disabled", first_content)  # prev is disabled
            self.assertIn('href="sports_02.html"', first_content)  # next points to sports_02

        # Check intermediate article (world_01.html)
        # Note: sports has 5 articles (sports_01 to sports_05). Next after sports_05 is world_01.
        world_path = os.path.join(self.output_dir, "world_01.html")
        with open(world_path, "r", encoding="utf-8") as f:
            world_content = f.read()
            self.assertIn('href="sports_05.html"', world_content)  # prev is sports_05
            self.assertIn('href="world_02.html"', world_content)   # next is world_02

        # Check last article (general_05.html)
        last_path = os.path.join(self.output_dir, "general_05.html")
        with open(last_path, "r", encoding="utf-8") as f:
            last_content = f.read()
            self.assertIn('href="general_04.html"', last_content)  # prev is general_04
            self.assertIn("End of Articles", last_content)        # next is disabled

    def test_no_ad_phrase_in_output(self):
        generate_site(self.curated, self.output_dir)
        for fname in os.listdir(self.output_dir):
            if fname.endswith(".html"):
                with open(os.path.join(self.output_dir, fname), "r", encoding="utf-8") as f:
                    content = f.read()
                    self.assertNotIn("Article continues after this advertisement", content)


if __name__ == "__main__":
    unittest.main()
