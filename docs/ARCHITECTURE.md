# Technical Architecture & Design Document

## 1. Overview

The **Philippine News Collector** is a local pipeline application designed to extract, sanitize, curate, and format news stories from the three primary Philippine daily English news publications:
- **Inquirer.net** (*Philippine Daily Inquirer*)
- **Philstar.com** (*The Philippine Star*)
- **Manila Times** (*The Manila Times*)

The goal is to deliver a distraction-free, plain-text reading digest formatted as standalone HTML files navigable locally without external dependencies.

---

## 2. System Architecture

```mermaid
flowchart TD
    CLI[CLI Entry Point: run.py / cli.py] --> Engine[News Collector Engine]
    
    subgraph Data Acquisition [Sources Layer]
        Engine --> Inq[InquirerSource]
        Engine --> Phil[PhilstarSource]
        Engine --> MT[ManilaTimesSource]
        
        Inq --> InqRSS[RSS Feeds: Sports, World, News]
        Phil --> PhilRSS[RSS Feeds: Sports, World, Headlines]
        MT --> MTRSS[RSS Feeds: Sports, World, News]
    end
    
    subgraph Processing & Sanitization
        InqRSS --> BodyExtract[Article Body Extraction]
        PhilRSS --> BodyExtract
        MTRSS --> BodyExtract
        
        BodyExtract --> Sanitizer[Sanitation Engine: news_collector/sanitizer.py]
        Sanitizer --> StripAd["Remove: 'Article continues after this advertisement'"]
        Sanitizer --> StripBoilerplate["Remove: 'READ NEXT', video promos, social embeds"]
    end
    
    subgraph Curation Pipeline [news_collector/pipeline.py]
        StripBoilerplate --> FilterDate["Date Filter: Asia/Manila (UTC+8)"]
        FilterDate --> FilterWords["Word Count Filter: > 300 words"]
        
        FilterWords --> SportsRoute["Category: Sports (Validated by sports keywords)"]
        FilterWords --> WorldRoute["Category: World News (Filtered for 0 Philippine references)"]
        FilterWords --> GeneralRoute["Category: General News (Non-Sports & Non-World)"]
        
        SportsRoute --> RankSports["Rank by Word Count Descending -> Top 5"]
        WorldRoute --> RankWorld["Rank by Word Count Descending -> Top 2"]
        GeneralRoute --> RankGeneral["Rank by Word Count Descending -> Top 5"]
    end
    
    subgraph Static Site Generator [news_collector/generator.py]
        RankSports --> GenSite[HTML Generator]
        RankWorld --> GenSite
        RankGeneral --> GenSite
        
        GenSite --> IndexFile["index.html (Table of Contents & Cards)"]
        GenSite --> ArticleFiles["sports_01-05.html, world_01-02.html, general_01-05.html"]
    end
```

---

## 3. Component Breakdown

### 3.1 Data Acquisition (`news_collector/sources/`)
- **`base.py` (`NewsSource`)**:
  - Implements shared XML parsing for RSS 2.0 and RDF channels.
  - Automatically resolves RFC 822 and ISO-8601 publish timestamps into timezone-aware datetimes.
  - Configures standard browser headers (`User-Agent`, `Accept`) to ensure requests mimic authentic browser traffic.
- **`inquirer.py` (`InquirerSource`)**:
  - Targets Inquirer's feed endpoints (`sports.inquirer.net/feed`, `globalnation.inquirer.net/feed`, `newsinfo.inquirer.net/feed`).
  - Scrapes article DOM containers (`#article_content`, `.entry-content`, `div[itemprop="articleBody"]`).
- **`philstar.py` (`PhilstarSource`)**:
  - Targets Philstar's section feeds (`/rss/sports`, `/rss/world`, `/rss/headlines`, `/rss/nation`, `/rss/business`).
  - Extracts text from `.article__writeup`, `#article-body`, and `.article__content`.
- **`manilatimes.py` (`ManilaTimesSource`)**:
  - Targets Manila Times feeds (`/sports/feed/`, `/world/feed/`, `/news/feed/`, `/business/feed/`).
  - Extracts text from `.article-body`, `.post-content`, and `.content-body`.

---

### 3.2 Content Sanitizer (`news_collector/sanitizer.py`)
The sanitizer performs rigorous cleanup before text reaches word counting or classification:
1. **Ad Removal**:
   - Matches and removes the exact phrase:
     `Article continues after this advertisement`
   - Case-insensitive regex handles surrounding whitespace, line breaks, and punctuation (`re.compile(r'(?i)\barticle\s+continues\s+after\s+this\s+advertisement\b[.:]?', re.IGNORECASE)`).
2. **Boilerplate Suppression**:
   - Removes trailing cross-links like `READ NEXT: ...`, `Related video:`, and `Subscribe to ...`.
3. **Typography & Whitespace Normalization**:
   - Strips non-standard spaces, removes empty paragraphs, and ensures clean double-newline paragraph separation (`\n\n`).

---

### 3.3 Curation Pipeline (`news_collector/pipeline.py`)

#### A. Timezone & "Published Today"
- Uses `Asia/Manila` (UTC+8).
- Checks whether `article.published_at.astimezone(PHILIPPINES_TZ).date() == target_date`.

#### B. Word Count Constraint
- Word count is computed as `len(content_text.split())`.
- Articles with $\le 300$ words are excluded.

#### C. Philippine Relevance Exclusion in World News
- To guarantee that selected World News articles are purely international affairs and not tied to the Philippines:
  - Scans both `article.title` and `article.content_text` with regex:
    ```python
    PHILIPPINES_REGEX = re.compile(
        r'\b(philippines?|filipino[s]?|manila|pinoy[s]?|malaca[ñn]ang|malacanang|'
        r'duterte|marcos\s+jr|bongbong|taguig|quezon\s+city|makati|cebu|davao|'
        r'bangko\s+sentral|ph)\b',
        re.IGNORECASE
    )
    ```
  - Any matching article is rejected from the World News category.

#### D. Headliner Bias vs. Opinion/Feature Suppression (General News)
- Opinion pieces, columns, editorials, interviews, and gaming/lifestyle reviews tend to have disproportionately long word counts (often 2,000+ words). Under a naive "longest" selection, they previously crowded out hard news headlines.
- The pipeline now identifies opinion and soft feature content using:
  - **URL Path Filters**: Excludes `/opinion/`, `/columns/`, `/editorials/`, `/features/`, `/lifestyle/`, `/entertainment/`, `/sunday-business-it/`, `/technology/`, `/gaming/`, etc.
  - **Title & Column Prefix Matching**: Detects markers such as `EDITORIAL:`, `OPINION:`, `COMMENTARY:`, `COLUMN:`, `ANALYSIS:`, `INTERVIEW WITH:`, `REVIEW:`, `Q&A:`, and typical Philippine column byline patterns (e.g. `As I See It`, `Point of View`, `Common Sense`).
- **Curation Strategy**:
  - General news candidates are segregated into **Hard-News Headliners** vs. **Opinion/Features**.
  - Both groups are sorted by word count descending.
  - The 5 General News slots are strictly filled with the longest **Headliners** first.
  - Opinion/feature pieces are only used as an emergency backfill if fewer than 5 qualifying hard-news headliners exist.

#### E. Sports Misclassification Guard
- Publishers occasionally post national news into their sports RSS feeds.
- The pipeline verifies that articles classified under "sports" contain genuine sports terminology (`game`, `tournament`, `championship`, `match`, `athlete`, `player`, `league`, `points`, `score`, `win`, `golf`, `basketball`, `tennis`, `boxing`, etc.).
- Articles lacking sports keywords are automatically reclassified to **General News**.

#### F. Ranking and Selection
- In each category:
  - Candidates are sorted by `word_count` descending (longest articles first).
  - Quotas: Top 5 Sports, Top 2 non-PH World News, Top 5 General News.

---

### 3.4 Static Site Generator (`news_collector/generator.py`)
- Emits pure HTML5 with embedded CSS for maximum portability.
- **`index.html`**:
  - Clean publication overview.
  - Category sections displaying article cards, publication badges, word counts, timestamps, and excerpts.
- **Article Pages (`sports_01.html`, ..., `world_01.html`, ..., `general_01.html`)**:
  - Minimalist layout optimized for reading (Georgia font, 720px column width, 1.75 line height).
  - Continuous bidirectional navigation:
    - **Previous Article** (e.g. `sports_05.html` links back to `sports_04.html`, `world_01.html` links back to `sports_05.html`).
    - **Next Article**.
    - **Back to Index**.
