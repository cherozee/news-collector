import html
import os
from datetime import date
from typing import Dict, List, Optional
from news_collector.models import Article


INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Daily News Digest - {digest_date}</title>
    <style>
        :root {{
            --bg-color: #fdfdfd;
            --card-bg: #ffffff;
            --text-color: #222222;
            --text-muted: #666666;
            --border-color: #e0e0e0;
            --link-color: #0b5394;
            --font-family: Georgia, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, serif;
        }}
        body {{
            font-family: var(--font-family);
            background-color: var(--bg-color);
            color: var(--text-color);
            line-height: 1.6;
            margin: 0;
            padding: 24px;
        }}
        .container {{
            max-width: 860px;
            margin: 0 auto;
        }}
        header {{
            border-bottom: 2px solid #333333;
            padding-bottom: 16px;
            margin-bottom: 32px;
        }}
        h1 {{
            font-size: 2.2rem;
            margin: 0 0 8px 0;
            font-weight: 700;
            letter-spacing: -0.5px;
        }}
        .meta-bar {{
            font-size: 0.95rem;
            color: var(--text-muted);
            display: flex;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 8px;
        }}
        .section-title {{
            font-size: 1.4rem;
            margin-top: 36px;
            margin-bottom: 16px;
            padding-bottom: 6px;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}
        .badge {{
            font-size: 0.8rem;
            padding: 3px 8px;
            border-radius: 4px;
            background-color: #f0f0f0;
            color: #444;
            font-weight: normal;
            font-family: sans-serif;
        }}
        .article-card {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 16px 20px;
            margin-bottom: 16px;
            transition: border-color 0.15s ease-in-out;
        }}
        .article-card:hover {{
            border-color: #999;
        }}
        .article-title {{
            font-size: 1.2rem;
            margin: 0 0 8px 0;
            line-height: 1.4;
        }}
        .article-title a {{
            color: var(--link-color);
            text-decoration: none;
        }}
        .article-title a:hover {{
            text-decoration: underline;
        }}
        .card-meta {{
            font-size: 0.85rem;
            color: var(--text-muted);
            margin-bottom: 10px;
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
        }}
        .card-excerpt {{
            font-size: 0.95rem;
            color: #444;
            margin: 0 0 10px 0;
        }}
        .card-actions {{
            font-size: 0.9rem;
            display: flex;
            justify-content: space-between;
        }}
        .card-actions a {{
            color: var(--link-color);
            text-decoration: none;
        }}
        .card-actions a:hover {{
            text-decoration: underline;
        }}
        .empty-notice {{
            font-style: italic;
            color: var(--text-muted);
            padding: 12px 0;
        }}
        footer {{
            margin-top: 48px;
            border-top: 1px solid var(--border-color);
            padding-top: 16px;
            text-align: center;
            font-size: 0.85rem;
            color: var(--text-muted);
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Daily News Digest</h1>
            <div class="meta-bar">
                <span><strong>Date:</strong> {digest_date} (Asia/Manila)</span>
                <span><strong>Sources:</strong> Inquirer.net, Philstar.com, The Manila Times</span>
                <span><strong>Total Curated:</strong> {total_articles} articles</span>
            </div>
        </header>

        <section id="sports-section">
            <div class="section-title">
                <span>Sports Headlines &amp; Action (Top {sports_count} Longest)</span>
                <span class="badge">{sports_count} articles</span>
            </div>
            {sports_cards}
        </section>

        <section id="world-section">
            <div class="section-title">
                <span>World News (No Philippine Ties - Top {world_count} Longest)</span>
                <span class="badge">{world_count} articles</span>
            </div>
            {world_cards}
        </section>

        <section id="general-section">
            <div class="section-title">
                <span>Headlines &amp; General News (Top {general_count} Longest)</span>
                <span class="badge">{general_count} articles</span>
            </div>
            {general_cards}
        </section>

        <footer>
            <p>Generated by Local Philippine News Collector Utility &bull; Plain Text &amp; Basic Formatting</p>
        </footer>
    </div>
</body>
</html>
"""

ARTICLE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - News Digest</title>
    <style>
        :root {{
            --bg-color: #fdfdfd;
            --text-color: #222222;
            --text-muted: #666666;
            --border-color: #e5e5e5;
            --link-color: #0b5394;
            --font-serif: Georgia, Cambria, "Times New Roman", Times, serif;
            --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }}
        body {{
            background-color: var(--bg-color);
            color: var(--text-color);
            font-family: var(--font-serif);
            margin: 0;
            padding: 0;
            line-height: 1.75;
            font-size: 1.15rem;
        }}
        .nav-bar {{
            background-color: #f7f7f7;
            border-bottom: 1px solid var(--border-color);
            padding: 10px 20px;
            font-family: var(--font-sans);
            font-size: 0.9rem;
            position: sticky;
            top: 0;
            z-index: 100;
        }}
        .nav-inner {{
            max-width: 760px;
            margin: 0 auto;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
        }}
        .nav-links {{
            display: flex;
            gap: 16px;
        }}
        .nav-links a, .nav-inner a {{
            color: var(--link-color);
            text-decoration: none;
            font-weight: 500;
        }}
        .nav-links a:hover, .nav-inner a:hover {{
            text-decoration: underline;
        }}
        .nav-disabled {{
            color: #aaa;
            cursor: default;
        }}
        .article-container {{
            max-width: 720px;
            margin: 36px auto 60px auto;
            padding: 0 20px;
        }}
        .category-tag {{
            font-family: var(--font-sans);
            font-size: 0.8rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #d32f2f;
            margin-bottom: 8px;
        }}
        h1 {{
            font-size: 2.1rem;
            line-height: 1.3;
            margin: 0 0 16px 0;
            font-weight: 700;
        }}
        .meta-box {{
            font-family: var(--font-sans);
            font-size: 0.9rem;
            color: var(--text-muted);
            border-top: 1px solid var(--border-color);
            border-bottom: 1px solid var(--border-color);
            padding: 10px 0;
            margin-bottom: 30px;
            display: flex;
            flex-wrap: wrap;
            gap: 16px;
            justify-content: space-between;
        }}
        .article-body p {{
            margin: 0 0 1.4em 0;
            text-align: justify;
            text-justify: inter-word;
        }}
        .bottom-nav {{
            font-family: var(--font-sans);
            font-size: 0.95rem;
            border-top: 2px solid var(--border-color);
            padding-top: 24px;
            margin-top: 48px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
        }}
        .bottom-nav a {{
            color: var(--link-color);
            text-decoration: none;
        }}
        .bottom-nav a:hover {{
            text-decoration: underline;
        }}
    </style>
</head>
<body>
    <nav class="nav-bar">
        <div class="nav-inner">
            <a href="index.html">&larr; Back to Index</a>
            <div class="nav-links">
                {top_prev_link}
                <span>Article {article_num} of {total_num}</span>
                {top_next_link}
            </div>
        </div>
    </nav>

    <div class="article-container">
        <div class="category-tag">{category_label}</div>
        <h1>{title}</h1>
        <div class="meta-box">
            <div>
                <strong>Publication:</strong> {publication} &bull;
                <strong>Date:</strong> {published_date}
            </div>
            <div>
                <strong>Word Count:</strong> {word_count} words &bull;
                <a href="{original_url}" target="_blank" rel="noopener noreferrer">Original Article &nearr;</a>
            </div>
        </div>

        <div class="article-body">
            {body_paragraphs}
        </div>

        <div class="bottom-nav">
            <div>{bottom_prev_link}</div>
            <div><a href="#top">&uarr; Back to Top</a> &bull; <a href="index.html">Index</a></div>
            <div>{bottom_next_link}</div>
        </div>
    </div>
</body>
</html>
"""


def _generate_card_html(article: Article, filename: str) -> str:
    """Generate HTML snippet for an article card in index.html."""
    excerpt = ""
    if article.paragraphs:
        excerpt = article.paragraphs[0]
        if len(excerpt) > 220:
            excerpt = excerpt[:220].rsplit(" ", 1)[0] + "..."

    date_str = article.published_at.strftime("%b %d, %Y %I:%M %p")
    safe_title = html.escape(article.title)
    safe_publication = html.escape(article.publication)
    safe_excerpt = html.escape(excerpt)

    return f"""
    <div class="article-card">
        <h3 class="article-title"><a href="{filename}">{safe_title}</a></h3>
        <div class="card-meta">
            <span><strong>Source:</strong> {safe_publication}</span>
            <span><strong>Published:</strong> {date_str}</span>
            <span><strong>Length:</strong> {article.word_count} words</span>
        </div>
        <p class="card-excerpt">{safe_excerpt}</p>
        <div class="card-actions">
            <a href="{filename}">Read Plain Text &rarr;</a>
            <a href="{article.url}" target="_blank" rel="noopener noreferrer">Original Webpage &nearr;</a>
        </div>
    </div>
    """


def generate_site(
    curated_articles: Dict[str, List[Article]],
    output_dir: str,
    target_date: Optional[date] = None,
) -> List[str]:
    """
    Generates index.html and individual article HTML files with navigation links.
    Returns list of created file paths.
    """
    os.makedirs(output_dir, exist_ok=True)
    created_files: List[str] = []

    sports = curated_articles.get("sports", [])
    world = curated_articles.get("world", [])
    general = curated_articles.get("general", [])

    # Order all articles sequentially for seamless Next/Previous reader flow
    all_articles: List[Article] = []

    # Assign filenames
    for idx, art in enumerate(sports, 1):
        art.html_filename = f"sports_{idx:02d}.html"
        all_articles.append(art)

    for idx, art in enumerate(world, 1):
        art.html_filename = f"world_{idx:02d}.html"
        all_articles.append(art)

    for idx, art in enumerate(general, 1):
        art.html_filename = f"general_{idx:02d}.html"
        all_articles.append(art)

    total_count = len(all_articles)

    # 1. Generate individual article pages with navigation
    for idx, art in enumerate(all_articles):
        article_num = idx + 1
        prev_art = all_articles[idx - 1] if idx > 0 else None
        next_art = all_articles[idx + 1] if idx < total_count - 1 else None

        # Previous Links
        if prev_art:
            top_prev_link = f'<a href="{prev_art.html_filename}">&larr; Prev</a>'
            bottom_prev_link = f'<a href="{prev_art.html_filename}">&larr; Prev: {html.escape(prev_art.title[:35])}...</a>'
        else:
            top_prev_link = '<span class="nav-disabled">&larr; Prev</span>'
            bottom_prev_link = '<span class="nav-disabled">&larr; First Article</span>'

        # Next Links
        if next_art:
            top_next_link = f'<a href="{next_art.html_filename}">Next &rarr;</a>'
            bottom_next_link = f'<a href="{next_art.html_filename}">Next: {html.escape(next_art.title[:35])}... &rarr;</a>'
        else:
            top_next_link = '<span class="nav-disabled">Next &rarr;</span>'
            bottom_next_link = '<span class="nav-disabled">End of Articles</span>'

        # Category label
        cat_lower = (art.category or "").lower()
        if cat_lower == "sports":
            category_label = "Sports News"
        elif cat_lower == "world":
            category_label = "World News (Non-PH)"
        else:
            category_label = "Headlines / General News"

        # Format paragraphs
        body_p = "\n".join(
            f"<p>{html.escape(p)}</p>"
            for p in (art.paragraphs or [art.content_text])
            if p.strip()
        )

        article_html = ARTICLE_TEMPLATE.format(
            title=html.escape(art.title),
            article_num=article_num,
            total_num=total_count,
            category_label=category_label,
            publication=html.escape(art.publication),
            published_date=art.published_at.strftime("%B %d, %Y, %I:%M %p PHT"),
            word_count=art.word_count,
            original_url=art.url,
            body_paragraphs=body_p,
            top_prev_link=top_prev_link,
            top_next_link=top_next_link,
            bottom_prev_link=bottom_prev_link,
            bottom_next_link=bottom_next_link,
        )

        article_path = os.path.join(output_dir, art.html_filename)
        with open(article_path, "w", encoding="utf-8") as f:
            f.write(article_html)
        created_files.append(article_path)

    # 2. Generate index.html
    sports_cards = "".join(_generate_card_html(a, a.html_filename) for a in sports) or '<div class="empty-notice">No sports articles found matching criteria for today.</div>'
    world_cards = "".join(_generate_card_html(a, a.html_filename) for a in world) or '<div class="empty-notice">No world news articles found matching criteria for today.</div>'
    general_cards = "".join(_generate_card_html(a, a.html_filename) for a in general) or '<div class="empty-notice">No general news articles found matching criteria for today.</div>'

    digest_date_str = (target_date or date.today()).strftime("%B %d, %Y")
    index_html = INDEX_TEMPLATE.format(
        digest_date=digest_date_str,
        total_articles=total_count,
        sports_count=len(sports),
        world_count=len(world),
        general_count=len(general),
        sports_cards=sports_cards,
        world_cards=world_cards,
        general_cards=general_cards,
    )

    index_path = os.path.join(output_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_html)
    created_files.append(index_path)

    return created_files
