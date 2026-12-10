from datetime import date, datetime
import logging
from typing import List, Optional
from bs4 import BeautifulSoup
import requests

from news_collector.models import Article
from news_collector.sanitizer import extract_clean_paragraphs, sanitize_text
from news_collector.sources.base import NewsSource, parse_date

logger = logging.getLogger(__name__)


class PhilstarSource(NewsSource):
    """Collector for Philstar.com articles."""

    FEEDS = {
        "sports": ["https://www.philstar.com/rss/sports"],
        "world": ["https://www.philstar.com/rss/world"],
        "general": [
            "https://www.philstar.com/rss/headlines",
            "https://www.philstar.com/rss/nation",
            "https://www.philstar.com/rss/business",
        ],
    }

    def __init__(self, session: Optional[requests.Session] = None):
        super().__init__("Philstar.com", session)

    def extract_article_content(self, html_text: str) -> List[str]:
        """Extract clean paragraphs from a Philstar article page."""
        soup = BeautifulSoup(html_text, "html.parser")

        # Strip ads, scripts, images, captions, and non-content
        for tag in soup(["script", "style", "aside", "nav", "header", "footer", "form", "noscript", "figure", "figcaption", "img"]):
            tag.decompose()

        for bad in soup.find_all(class_=lambda c: c and any(
            x in c.lower() for x in ["advertisement", "ad-container", "social-share", "related-articles", "ad__wrap", "caption", "credit", "article__image"]
        )):
            bad.decompose()

        # Philstar selectors
        content_elem = (
            soup.find("div", class_="article__writeup")
            or soup.find("div", id="article-body")
            or soup.find("div", class_="article__content")
            or soup.find("div", itemprop="articleBody")
        )

        container = content_elem or soup
        raw_paragraphs = [p.get_text().strip() for p in container.find_all("p") if p.get_text().strip()]
        return extract_clean_paragraphs(raw_paragraphs)

    def fetch_article_detail(self, item_meta: dict, category: str) -> Optional[Article]:
        """Fetch full webpage content for an RSS item."""
        url = item_meta["url"]
        try:
            resp = self.session.get(url, timeout=12)
            if resp.status_code != 200:
                logger.warning(f"Failed to fetch {url}: status {resp.status_code}")
                return None

            html_text = resp.text
            paragraphs = self.extract_article_content(html_text)
            if not paragraphs:
                return None

            full_text = "\n\n".join(paragraphs)
            sanitized = sanitize_text(full_text)
            cleaned_paras = [p for p in sanitized.split("\n\n") if p.strip()]

            # Published date
            published_at = item_meta.get("published_at")
            if not published_at:
                soup = BeautifulSoup(html_text, "html.parser")
                meta_time = soup.find("meta", property="article:published_time")
                if meta_time and meta_time.get("content"):
                    published_at = parse_date(meta_time["content"])
                if not published_at:
                    published_at = datetime.now()

            return Article(
                title=item_meta["title"],
                url=url,
                publication=self.name,
                category=category,
                published_at=published_at,
                content_text=sanitized,
                paragraphs=cleaned_paras,
                word_count=len(sanitized.split()),
            )
        except Exception as e:
            logger.warning(f"Error fetching article detail for {url}: {e}")
            return None

    def fetch_articles_for_category(
        self, category: str, feed_url: str, target_date: date
    ) -> List[Article]:
        articles = []
        items = self.fetch_rss_items(feed_url)
        for item in items:
            art = self.fetch_article_detail(item, category)
            if art:
                articles.append(art)
        return articles

    def collect_all_candidates(self, target_date: date) -> List[Article]:
        all_articles = []
        for category, feeds in self.FEEDS.items():
            for feed_url in feeds:
                arts = self.fetch_articles_for_category(category, feed_url, target_date)
                all_articles.extend(arts)
        return all_articles
