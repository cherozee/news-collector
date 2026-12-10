# Philippine News Collector Utility

A local Python utility that fetches news articles published today from **Inquirer.net**, **Philstar.com**, and **The Manila Times**, filters them by word count and category, sanitizes unwanted advertising boilerplate, and produces an easily navigable, clean HTML reading digest.

---

## Features

- **Multi-Publication Collection**: Pulls RSS feeds and article contents across:
  - *Philippine Daily Inquirer* (`inquirer.net`)
  - *The Philippine Star* (`philstar.com`)
  - *The Manila Times* (`manilatimes.net`)
- **Strict Today Filter**: Filters articles published on the current calendar day in the **Philippine timezone** (`Asia/Manila`, UTC+8).
- **Minimum Word Count**: Strictly excludes articles shorter than 300 words.
- **Quota & Ranking Rules (25 Articles Total)**:
  - **10 Sports Articles**: The longest 10 sports articles found for today across all publications, strongly biased toward live game action, match recaps, tournament results, and team news (opinion columns and soft features deprioritized).
  - **5 World News Articles**: The longest 5 international news articles that **do not mention or relate to the Philippines** (checks for `Philippines`, `Philippine`, `Filipino`, `Manila`, etc.).
  - **10 General News Articles**: The longest 10 hard-news headliners (national events, governance, defense, public policy, disaster updates), filtering out opinion columns, editorials, interviews, and lifestyle essays.
- **Text Sanitation**:
  - Automatically strips `"Article continues after this advertisement"` whenever and wherever it appears.
  - Cleans editorial boilerplate (e.g. `READ NEXT:`, social links, ad wrappers).
- **Distraction-Free HTML Digest**:
  - Generates a central `index.html` dashboard categorizing all 25 articles with word counts, publication badges, and direct links.
  - Generates individual article pages (`sports_01-10.html`, `world_01-05.html`, `general_01-10.html`) in clean, legible typography with sequential **Previous** and **Next** navigation links plus **Back to Index**.

---

## Installation & Requirements

Python 3.10+ is required. Dependencies are listed in `requirements.txt`:

```bash
pip install -r requirements.txt
```

*(Core dependencies: `beautifulsoup4`, `requests`, `python-dateutil`)*

---

## Usage

### Run Default Collection for Today:
```bash
python run.py
```
This fetches today's news and generates the HTML digest in `./output/`.

### Open the Digest:
Open `./output/index.html` in any web browser.

### Custom Options:
```bash
# Specify custom output directory and date
python run.py --output-dir ./my_digest --date 2026-11-26

# Adjust article counts or minimum word threshold
python run.py --min-words 400 --sports-count 10 --world-count 5 --general-count 10

# Enable verbose logging to see feed scanning details
python run.py --verbose
```

### CLI Flag Reference:
| Flag | Description | Default |
|------|-------------|---------|
| `--output-dir`, `-o` | Target directory for generated HTML files | `./output` |
| `--date`, `-d` | Publication date in `YYYY-MM-DD` | Today in `Asia/Manila` |
| `--min-words` | Minimum word count filter | `300` |
| `--sports-count` | Number of sports articles to select | `10` |
| `--world-count` | Number of non-PH world news articles | `5` |
| `--general-count` | Number of general news articles | `10` |
| `--verbose`, `-v` | Output detailed scanning and parsing logs | `False` |

---

## Documentation

- **[User Guide & Operations Manual](docs/USER_GUIDE.md)**: Daily usage, Windows double-click shortcut, archiving, and Windows Task Scheduler automation.
- **[Technical Architecture & Design](docs/ARCHITECTURE.md)**: System design, scraping layer, regex filters, curation pipeline, and HTML generator details.

---

## Running Automated Tests

A comprehensive unit test suite is included in `tests/`:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```
