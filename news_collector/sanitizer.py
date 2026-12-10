import re
from typing import List


AD_PATTERN = re.compile(
    r'(?i)\barticle\s+continues\s+after\s+this\s+advertisement\b[.:]?',
    re.IGNORECASE
)

# Common editorial and boilerplate patterns in PH news sites
BOILERPLATE_PATTERNS = [
    re.compile(r'(?i)^\s*read\s+next\s*:?.*$', re.MULTILINE),
    re.compile(r'(?i)^\s*subscribe\s+to\s+inquirer\s+plus.*$', re.MULTILINE),
    re.compile(r'(?i)^\s*related\s+(?:video|story|stories|article|articles)\s*:?.*$', re.MULTILINE),
    re.compile(r'(?i)^\s*follow\s+us\s+on\s+.*$', re.MULTILINE),
]

# Patterns for photo credits and photo captions
PHOTO_CREDIT_PATTERNS = [
    re.compile(r'(?i)^\s*\(?\s*(?:file\s+)?photo\s*(?:courtesy\s+of|by|from|credit)?\s*:?.*?\)?\s*$', re.MULTILINE),
    re.compile(r'(?i)^\s*\(?\s*(?:inquirer|philstar|the\s+star|star|the\s+manila\s+times|manila\s+times|afp|ap|reuters|getty(?:\s+images)?|epa|pna|xinhua|kyodo|bloomberg)\s*(?:file\s+)?photo\s*\)?\s*$', re.MULTILINE),
    re.compile(r'(?i)^\s*\(?\s*(?:the\s+)?(?:star|inquirer|manila\s+times|philstar(?:\.com)?)\s*(?:[/:—–-]\s*file|\s+file\s+photo)\s*\)?\s*$', re.MULTILINE),
    re.compile(r'(?i)^\s*contributed\s+photo\s*$', re.MULTILINE),
    re.compile(r'(?i)^\s*\(?\s*photo\s+release\s*\)?\s*$', re.MULTILINE),
    re.compile(r'(?i)^\s*\[?\s*photo\s+credit\s*:?.*?\]?\s*$', re.MULTILINE),
    re.compile(r'(?i)^\s*\(?\s*photo\s+by\s+[A-Za-z0-9\s.,\'-]+(?:\s*[/]\s*[A-Za-z0-9\s.,\'-]+)?\)?\s*$', re.MULTILINE),
    re.compile(r'(?i)^\s*in\s+this\s+(?:file\s+|handout\s+)?photo\b.*$', re.MULTILINE),
    re.compile(r'(?i)^\s*this\s+(?:undated\s+)?(?:handout\s+|file\s+)?photo\b.*$', re.MULTILINE),
    re.compile(r'(?i)^.*?\b(?:photo\s+by|photo\s+courtesy\s+of|image\s+courtesy\s+of)\s+[A-Za-z0-9\s.,\'-]+$', re.MULTILINE),
]

INLINE_PHOTO_CREDIT_PATTERN = re.compile(
    r'(?i)\s*[\(\[](?:(?:file\s+)?photo\s*(?:by|courtesy|credit)?[^\]\)]*|(?:AFP|AP|Reuters|STAR|Inquirer|Manila Times)\s*/\s*File)[\)\]]',
    re.IGNORECASE
)


def is_photo_caption_or_credit(paragraph: str) -> bool:
    """Check if a paragraph is an image caption, photo credit, or image description."""
    text = paragraph.strip()
    if not text:
        return False

    for pat in PHOTO_CREDIT_PATTERNS:
        if pat.match(text):
            return True

    # Short isolated lines (<= 15 words) containing photo agency/credit patterns
    words = text.split()
    if len(words) <= 15:
        # Check for agency slash credit (e.g. 'UN News/Laura', 'AFP/File', 'STAR/Michael Varcas', 'Philstar.com/File')
        if re.search(r'(?i)\b(?:afp|ap|reuters|getty|pna|star|inquirer|manila\s+times|philstar(?:\.com)?|un\s+news)/', text):
            return True
        # Starts with Photo: or Image: or Credit:
        if re.match(r'(?i)^(photo|image|credit|courtesy)\s*[:—–-]', text):
            return True

    return False


def sanitize_text(text: str) -> str:
    """Sanitize article text by removing specified advertisement disclaimers, boilerplate, and photo credits/captions."""
    if not text:
        return ""

    # Split into paragraphs and filter through clean paragraph extractor
    raw_paras = [p.strip() for p in text.split("\n") if p.strip()]
    cleaned_paras = extract_clean_paragraphs(raw_paras)
    return "\n\n".join(cleaned_paras)


def extract_clean_paragraphs(raw_paragraphs: List[str]) -> List[str]:
    """Clean a list of raw paragraph strings, stripping unwanted phrases, photo captions/credits, and empty elements."""
    cleaned = []
    for p in raw_paragraphs:
        # Check if entire paragraph is a photo caption or credit
        if is_photo_caption_or_credit(p):
            continue

        # Strip AD text
        cleaned_p = AD_PATTERN.sub("", p).strip()
        for pattern in BOILERPLATE_PATTERNS:
            cleaned_p = pattern.sub("", cleaned_p).strip()

        # Remove inline photo credits like (Photo by John Doe) or (STAR / File)
        cleaned_p = INLINE_PHOTO_CREDIT_PATTERN.sub("", cleaned_p).strip()

        # Re-check after removing inline credits
        if is_photo_caption_or_credit(cleaned_p):
            continue

        # Normalize inner spaces
        cleaned_p = " ".join(cleaned_p.split())
        if cleaned_p:
            cleaned.append(cleaned_p)

    return cleaned


def count_words(text: str) -> int:
    """Count words in text based on whitespace-separated tokens."""
    if not text:
        return 0
    return len(text.split())
