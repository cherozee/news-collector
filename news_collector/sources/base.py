import abc
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import logging
import re
from typing import List, Optional
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from dateutil import parser as date_parser
import requests

from news_collector.models import Article
from news_collector.sanitizer import extract_clean_paragraphs, sanitize_text

logger = logging.getLogger(__name__)

PHILIPPINES_TZ = timezone(timedelta(hours=8))

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_date(date_str: str) -> Optional[datetime]:
    """Parse dates from RSS pubDate or HTML meta tags into a timezone-aware datetime."""
    if not date_str:
        return None
    try:
        dt = parsedate_to_datetime(date_str.strip())
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=PHILIPPINES_TZ)
        return dt
    except Exception:
        pass

    try:
        dt = date_parser.parse(date_str.strip())
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=PHILIPPINES_TZ)
        return dt
    except Exception as e:
        logger.debug(f"Failed to parse date string '{date_str}': {e}")
        return None


class NewsSource(abc.ABC):
    """Abstract base class for a news publication source."""

    def __init__(self, name: str, session: Optional[requests.Session] = None):
        self.name = name
        self.session = session or requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    @abc.abstractmethod
    def fetch_articles_for_category(
        self, category: str, feed_url: str, target_date: date
    ) -> List[Article]:
        """Fetch candidate articles for a specific category and target date."""
        pass

    @abc.abstractmethod
    def collect_all_candidates(self, target_date: date) -> List[Article]:
        """Collect all candidate articles for the day across all sections."""
        pass

    def fetch_rss_items(self, feed_url: str) -> List[dict]:
        """Fetch and parse an RSS feed, returning item dicts."""
        items = []
        try:
            resp = self.session.get(feed_url, timeout=12)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)

            # RSS 2.0 / RDF item search
            channel = root.find("channel")
            raw_items = channel.findall("item") if channel is not None else root.findall(".//item")

            for item in raw_items:
                title_elem = item.find("title")
                link_elem = item.find("link")
                pub_elem = item.find("pubDate")
                desc_elem = item.find("description")

                title = title_elem.text.strip() if title_elem is not None and title_elem.text else ""
                # Some feeds have link in text, others in attribute
                link = ""
                if link_elem is not None:
                    link = (link_elem.text or link_elem.attrib.get("href", "")).strip()

                pub_date_str = pub_elem.text.strip() if pub_elem is not None and pub_elem.text else ""
                pub_date = parse_date(pub_date_str)

                desc = desc_elem.text.strip() if desc_elem is not None and desc_elem.text else ""

                if link and title:
                    items.append({
                        "title": title,
                        "url": link,
                        "published_at": pub_date,
                        "description": desc,
                    })
        except Exception as e:
            logger.warning(f"Error fetching RSS from {feed_url}: {e}")

        return items

    def extract_article_body_from_html(self, html_content: str) -> List[str]:
        """Generic fallback extractor for article paragraphs from HTML."""
        soup = BeautifulSoup(html_content, "html.parser")

        # Decompose non-content tags including images, figures, and captions
        for tag in soup(["script", "style", "noscript", "aside", "nav", "header", "footer", "form", "figure", "figcaption", "img"]):
            tag.decompose()

        # Remove elements with advertising / social / caption / credit class names
        for bad in soup.find_all(class_=re.compile(r'(?i)(ad-|ad_|advertisement|social-share|newsletter|sidebar|comments|caption|credit|featured-image|article-image|media-image|hero-image)')):
            bad.decompose()

        # Search for primary article container
        article_elem = (
            soup.find("article")
            or soup.find(itemprop="articleBody")
            or soup.find(class_=re.compile(r'(?i)(article[-_]?body|entry[-_]?content|story[-_]?content|post[-_]?content)'))
            or soup.find("main")
        )

        container = article_elem or soup

        raw_paragraphs = []
        for p in container.find_all("p"):
            text = p.get_text().strip()
            if text:
                raw_paragraphs.append(text)

        return extract_clean_paragraphs(raw_paragraphs)
