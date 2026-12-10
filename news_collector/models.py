from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class Article:
    """Represents a collected news article."""
    title: str
    url: str
    publication: str  # e.g., "Inquirer.net", "Philstar.com", "The Manila Times"
    category: str     # "sports", "world", or "general"
    published_at: datetime
    content_text: str
    paragraphs: List[str] = field(default_factory=list)
    word_count: int = 0
    html_filename: str = ""
    author: Optional[str] = None

    def __post_init__(self):
        if not self.word_count and self.content_text:
            self.word_count = len(self.content_text.split())
        if not self.paragraphs and self.content_text:
            self.paragraphs = [p.strip() for p in self.content_text.split("\n\n") if p.strip()]
