from datetime import date, datetime, timezone, timedelta
import re
from typing import Dict, List
try:
    from zoneinfo import ZoneInfo
except ImportError:
    # Python < 3.9 fallback if ever needed
    ZoneInfo = None  # type: ignore

from news_collector.models import Article

# Philippine Time is UTC+8
PHILIPPINES_TZ = ZoneInfo("Asia/Manila") if ZoneInfo else timezone(timedelta(hours=8))

# Regex matching any ties or references to the Philippines
PHILIPPINES_REGEX = re.compile(
    r'\b(philippines?|filipino[s]?|manila|pinoy[s]?|malaca[ñn]ang|malacanang|'
    r'duterte|marcos\s+jr|bongbong|taguig|quezon\s+city|makati|cebu|davao|'
    r'bangko\s+sentral|ph)\b',
    re.IGNORECASE
)

# Sports validation keywords to guard against publisher miscategorization
SPORTS_KEYWORDS_REGEX = re.compile(
    r'\b(game[s]?|team[s]?|score[sd]?|coach(?:es|ed)?|tournament[s]?|cup|championship[s]?|match(?:es)?|'
    r'athlete[s]?|player[s]?|league[s]?|points?|win(?:s|ning|ner[s]?)?|round[s]?|medal[s]?|race[s]?|run[s]?|'
    r'golf|basketball|volleyball|tennis|boxing|football|soccer|f1|nba|pba|pvl|atp|wta|'
    r'quarterback|playoff[s]?|semis|finals|defend(?:er|s)?|roster[s]?|billiards|gymnastics|'
    r'shooters?|quarter|halftime|batsman|bowler|wicket|putt|birdie|bogey)\b',
    re.IGNORECASE
)

# Regex matching URL paths for opinion pieces, columns, editorials, and soft features
OPINION_FEATURE_URL_REGEX = re.compile(
    r'/(opinion|columns?|columnists?|editorials?|features?|lifestyle|entertainment|'
    r'sunday-business-it|technology|gaming|reviews?|culture|arts-culture|all-star|'
    r'letters-to-the-editor|point-of-view)/',
    re.IGNORECASE
)

# Regex matching title patterns indicating opinion, columns, reviews, or interview features
OPINION_FEATURE_TITLE_REGEX = re.compile(
    r'(?i)(^|\b)(editorial\b|opinion\b|commentary\b|column\b|analysis\b|'
    r'review\b|interview\s+with\b|q&a\b|buyers?\s+guide|how\s+to\b|'
    r'why\s+[\w\s]+\s+(?:should|must|needs?)\b|'
    r'as\s+i\s+see\s+it|point\s+of\s+view|on\s+the\s+contrary|at\s+ground\s+level|'
    r'common\s+sense|backchannel|shooting\s+straight|hindsight|'
    r'babe[\'’]s\s+eye\s+view|straight\s+from\s+the\s+shoulder|'
    r'in\s+retrospect|walk\s+the\s+talk|my\s+take|from\s+where\s+i\s+sit|'
    r'look\s+back|inside\s+track|from\s+the\s+stands|courtside\s+view)\b',
    re.IGNORECASE
)


def get_philippines_today() -> date:
    """Return today's date in Asia/Manila (UTC+8)."""
    return datetime.now(PHILIPPINES_TZ).date()


def is_published_on_date(dt: datetime, target_date: date) -> bool:
    """Check if a datetime corresponds to the target date in Philippine timezone."""
    if dt.tzinfo is None:
        # If naive, assume Philippine timezone
        dt = dt.replace(tzinfo=PHILIPPINES_TZ)
    local_dt = dt.astimezone(PHILIPPINES_TZ)
    return local_dt.date() == target_date


def has_philippines_relevance(article: Article) -> bool:
    """Check if the article title or content has any connection or mention of the Philippines."""
    text_to_check = f"{article.title} {article.content_text}"
    return bool(PHILIPPINES_REGEX.search(text_to_check))


def is_sports_article(article: Article) -> bool:
    """Validate that an article actually pertains to sports."""
    text_to_check = f"{article.title} {article.content_text}"
    return bool(SPORTS_KEYWORDS_REGEX.search(text_to_check))


def is_opinion_or_feature(article: Article) -> bool:
    """Check if the article is an opinion piece, editorial, column, interview, or soft feature."""
    if OPINION_FEATURE_URL_REGEX.search(article.url):
        return True
    if OPINION_FEATURE_TITLE_REGEX.search(article.title):
        return True
    return False


def filter_and_select_articles(
    articles: List[Article],
    target_date: date,
    min_words: int = 300,
    sports_count: int = 10,
    world_count: int = 5,
    general_count: int = 10,
) -> Dict[str, List[Article]]:
    """
    Filters articles by target date and minimum word count (> min_words),
    then selects the longest qualifying articles for:
      - Sports (top sports_count, biased toward headliners/game action)
      - World News without Philippines ties (top world_count)
      - General News non-sports/non-world (top general_count, biased toward headliners)
    """
    # 1. Filter by date and word count (> min_words)
    eligible_articles: List[Article] = []
    seen_urls = set()

    for art in articles:
        if art.url in seen_urls:
            continue
        if not is_published_on_date(art.published_at, target_date):
            continue
        if art.word_count <= min_words:
            continue

        seen_urls.add(art.url)
        eligible_articles.append(art)

    # 2. Segregate by category
    sports_candidates: List[Article] = []
    world_candidates: List[Article] = []
    general_candidates: List[Article] = []

    for art in eligible_articles:
        cat = (art.category or "").strip().lower()
        if cat == "sports" and is_sports_article(art):
            sports_candidates.append(art)
        elif cat == "world":
            # Must NOT mention or be tied to the Philippines
            if not has_philippines_relevance(art):
                world_candidates.append(art)
        else:
            general_candidates.append(art)

    # 3. World News: sort by word_count descending
    world_candidates.sort(key=lambda x: x.word_count, reverse=True)
    selected_world = world_candidates[:world_count]

    # 4. Sports News: bias toward headliners (matches, recaps, scores) and less on opinion/commentary
    sports_headliners: List[Article] = []
    sports_opinion_features: List[Article] = []

    for art in sports_candidates:
        if is_opinion_or_feature(art):
            sports_opinion_features.append(art)
        else:
            sports_headliners.append(art)

    sports_headliners.sort(key=lambda x: x.word_count, reverse=True)
    sports_opinion_features.sort(key=lambda x: x.word_count, reverse=True)

    selected_sports = sports_headliners[:sports_count]
    if len(selected_sports) < sports_count:
        needed = sports_count - len(selected_sports)
        selected_sports.extend(sports_opinion_features[:needed])

    # 5. General News: bias toward headliners and less on opinion/features
    headliners: List[Article] = []
    opinion_features: List[Article] = []

    for art in general_candidates:
        if is_opinion_or_feature(art):
            opinion_features.append(art)
        else:
            headliners.append(art)

    # Rank both subsets by word count descending
    headliners.sort(key=lambda x: x.word_count, reverse=True)
    opinion_features.sort(key=lambda x: x.word_count, reverse=True)

    # Fill general news quota with hard-news headliners first
    selected_general = headliners[:general_count]
    # Backfill with remaining articles only if fewer than general_count headliners exist
    if len(selected_general) < general_count:
        needed = general_count - len(selected_general)
        selected_general.extend(opinion_features[:needed])

    return {
        "sports": selected_sports,
        "world": selected_world,
        "general": selected_general,
    }
