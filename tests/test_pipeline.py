from datetime import date, datetime, timedelta, timezone
import unittest

from news_collector.models import Article
from news_collector.pipeline import (
    filter_and_select_articles,
    has_philippines_relevance,
    is_published_on_date,
    PHILIPPINES_TZ,
)


def make_dummy_article(
    title: str,
    category: str,
    publication: str = "Inquirer.net",
    published_at: datetime = None,
    word_count: int = 350,
    content: str = "",
    url: str = "",
) -> Article:
    if published_at is None:
        published_at = datetime.now(PHILIPPINES_TZ)
    if not content:
        content = " ".join(["word"] * word_count)
    if not url:
        url = f"https://example.com/{category}/{title.lower().replace(' ', '-')}"

    return Article(
        title=title,
        url=url,
        publication=publication,
        category=category,
        published_at=published_at,
        content_text=content,
        word_count=word_count,
    )


class TestPipeline(unittest.TestCase):

    def setUp(self):
        self.today = date(2026, 11, 19)
        self.today_dt = datetime(2026, 11, 19, 14, 30, tzinfo=PHILIPPINES_TZ)
        self.yesterday_dt = datetime(2026, 11, 18, 14, 30, tzinfo=PHILIPPINES_TZ)

    def test_date_filter(self):
        self.assertTrue(is_published_on_date(self.today_dt, self.today))
        self.assertFalse(is_published_on_date(self.yesterday_dt, self.today))

    def test_philippines_relevance_detection(self):
        art_clean = make_dummy_article(
            title="French parliament debates annual energy transition policy",
            category="world",
            content="European officials gathered in Paris to negotiate emission targets."
        )
        self.assertFalse(has_philippines_relevance(art_clean))

        art_with_ph = make_dummy_article(
            title="Global trade summit concludes in Geneva",
            category="world",
            content="Delegates from the Philippines and ASEAN joined discussions on maritime tariffs."
        )
        self.assertTrue(has_philippines_relevance(art_with_ph))

        art_with_filipino = make_dummy_article(
            title="International festival honors cultural diversity",
            category="world",
            content="Performers from Filipino communities joined the multicultural parade."
        )
        self.assertTrue(has_philippines_relevance(art_with_filipino))

        art_with_manila = make_dummy_article(
            title="Flight routes expanded across Southeast Asia",
            category="world",
            content="Airlines announce direct flights connecting Tokyo, Manila, and Sydney."
        )
        self.assertTrue(has_philippines_relevance(art_with_manila))

    def test_word_count_filtering(self):
        art_short = make_dummy_article("Short Game", "sports", published_at=self.today_dt, word_count=299, content="basketball " * 299)
        art_exact = make_dummy_article("Border Game", "sports", published_at=self.today_dt, word_count=300, content="basketball " * 300)
        art_long = make_dummy_article("Long Game", "sports", published_at=self.today_dt, word_count=301, content="basketball " * 301)

        result = filter_and_select_articles(
            [art_short, art_exact, art_long],
            target_date=self.today,
            min_words=300,
            sports_count=5,
        )
        self.assertEqual(len(result["sports"]), 1)
        self.assertEqual(result["sports"][0].title, "Long Game")

    def test_sports_article_validation(self):
        art_real_sports = make_dummy_article(
            title="Lakers win championship game in overtime thriller",
            category="sports",
            content="The basketball team scored 112 points with the coach calling timeout."
        )
        self.assertTrue(has_philippines_relevance(art_real_sports) is False)
        from news_collector.pipeline import is_sports_article
        self.assertTrue(is_sports_article(art_real_sports))

        art_fake_sports = make_dummy_article(
            title="Bangsamoro peace deal on track to full implementation",
            category="sports",
            content="The government and former combatants negotiate normalization protocols and livelihood programs."
        )
        self.assertFalse(is_sports_article(art_fake_sports))

    def test_longest_selection_and_ranking(self):
        # Create 7 sports articles of varying lengths with genuine sports content
        sports_arts = [
            make_dummy_article(
                f"Sports Game {i}",
                "sports",
                published_at=self.today_dt,
                word_count=400 + i * 50,
                content=f"The basketball championship match reached round {i} with player scoring points. " + " ".join(["game"] * (400 + i * 50 - 15))
            )
            for i in range(7)
        ]
        # Create 4 world articles (2 without PH, 2 with PH)
        world_clean_1 = make_dummy_article(
            "German Elections", "world", published_at=self.today_dt, word_count=500,
            content="Chancellor speaks on budget." + " test" * 495
        )
        world_clean_2 = make_dummy_article(
            "Japan Tech Breakthrough", "world", published_at=self.today_dt, word_count=800,
            content="Tokyo researchers develop quantum chip." + " test" * 790
        )
        world_with_ph = make_dummy_article(
            "ASEAN Summit", "world", published_at=self.today_dt, word_count=1200,
            content="Philippines president joins global leaders in dialogue." + " test" * 1190
        )
        # Create 7 general news articles
        gen_arts = [
            make_dummy_article(f"General {i}", "general", published_at=self.today_dt, word_count=350 + i * 100)
            for i in range(7)
        ]

        all_candidates = sports_arts + [world_clean_1, world_clean_2, world_with_ph] + gen_arts

        selected = filter_and_select_articles(
            all_candidates,
            target_date=self.today,
            min_words=300,
            sports_count=5,
            world_count=2,
            general_count=5,
        )

        # 5 sports articles
        self.assertEqual(len(selected["sports"]), 5)
        # Verify sorted descending by word count
        for i in range(len(selected["sports"]) - 1):
            self.assertGreaterEqual(selected["sports"][i].word_count, selected["sports"][i + 1].word_count)

        # 2 world articles without Philippines mention
        self.assertEqual(len(selected["world"]), 2)
        self.assertEqual(selected["world"][0].title, "Japan Tech Breakthrough")
        self.assertEqual(selected["world"][1].title, "German Elections")
        # Ensure the 1200-word article mentioning Philippines was excluded
        self.assertNotIn("ASEAN Summit", [a.title for a in selected["world"]])

        # 5 general articles
        self.assertEqual(len(selected["general"]), 5)
        for i in range(len(selected["general"]) - 1):
            self.assertGreaterEqual(selected["general"][i].word_count, selected["general"][i + 1].word_count)

    def test_headliner_bias_over_opinion_and_features(self):
        # 5 Hard news headliners with moderate lengths (400 - 800 words)
        headliners = [
            make_dummy_article(
                title=f"Senate approves revised tax reform measure {i}",
                category="general",
                published_at=self.today_dt,
                word_count=400 + i * 100,
                url=f"https://example.com/newsinfo/tax-bill-{i}"
            )
            for i in range(5)
        ]
        # 3 Very long opinion / interview / feature pieces (1200 - 2500 words)
        opinion_interview = make_dummy_article(
            title="Interview with Slovenian Foreign Minister Tone Kajzer",
            category="general",
            published_at=self.today_dt,
            word_count=2349,
            url="https://example.com/opinion/interview-kajzer"
        )
        editorial_piece = make_dummy_article(
            title="EDITORIAL - Reassessing the national economic roadmap",
            category="general",
            published_at=self.today_dt,
            word_count=1800,
            url="https://example.com/editorial/economic-roadmap"
        )
        gaming_feature = make_dummy_article(
            title="Grand Theft Auto: the evolution of a controversial franchise",
            category="general",
            published_at=self.today_dt,
            word_count=1500,
            url="https://example.com/technology/gaming/gta-evolution"
        )

        all_candidates = headliners + [opinion_interview, editorial_piece, gaming_feature]

        selected = filter_and_select_articles(
            all_candidates,
            target_date=self.today,
            min_words=300,
            general_count=5,
        )

        # Ensure all 5 selected articles are the genuine headliners, despite being shorter than the opinion pieces
        selected_titles = [a.title for a in selected["general"]]
        self.assertEqual(len(selected["general"]), 5)
        for h in headliners:
            self.assertIn(h.title, selected_titles)
        self.assertNotIn(opinion_interview.title, selected_titles)
        self.assertNotIn(editorial_piece.title, selected_titles)
        self.assertNotIn(gaming_feature.title, selected_titles)

    def test_sports_headliner_bias_over_opinion_and_features(self):
        # 10 genuine game recaps and match headliners
        sports_headliners = [
            make_dummy_article(
                title=f"Lakers top Warriors 115-110 in overtime thriller {i}",
                category="sports",
                published_at=self.today_dt,
                word_count=450 + i * 20,
                content="Basketball game with points scored by players in fourth quarter." + " basketball" * 400,
                url=f"https://example.com/sports/game-recap-{i}"
            )
            for i in range(10)
        ]
        # Opinion and commentary sports articles with high word counts
        sports_opinion_1 = make_dummy_article(
            title="Why Ateneo should treat this postseason with a lot of humility",
            category="sports",
            published_at=self.today_dt,
            word_count=1600,
            content="Team basketball commentary and essay about coach tactics." + " basketball" * 1550,
            url="https://example.com/sports/opinion/ateneo-humility"
        )
        sports_opinion_2 = make_dummy_article(
            title="COMMENTARY: The long-term trajectory of national basketball",
            category="sports",
            published_at=self.today_dt,
            word_count=1800,
            content="Basketball analysis column discussing tournament rules." + " basketball" * 1750,
            url="https://example.com/sports/columns/national-trajectory"
        )

        all_candidates = sports_headliners + [sports_opinion_1, sports_opinion_2]

        selected = filter_and_select_articles(
            all_candidates,
            target_date=self.today,
            min_words=300,
            sports_count=10,
        )

        self.assertEqual(len(selected["sports"]), 10)
        selected_titles = [a.title for a in selected["sports"]]
        for sh in sports_headliners:
            self.assertIn(sh.title, selected_titles)
        self.assertNotIn(sports_opinion_1.title, selected_titles)
        self.assertNotIn(sports_opinion_2.title, selected_titles)


if __name__ == "__main__":
    unittest.main()
