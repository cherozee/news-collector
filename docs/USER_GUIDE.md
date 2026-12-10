# User Guide & Operations Manual

This guide covers daily usage, automation options, configuration flags, and troubleshooting for the **Philippine News Collector**.

---

## 1. Quick Start

### Option A: The One-Click Windows Shortcut (Easiest)
In Windows File Explorer, navigate to:
```text
L:\projects\news-collector
```
Double-click:
```text
update_news.bat
```
This script runs the collector, updates `./output/`, and launches `index.html` in your default browser automatically.

---

### Option B: Running from Terminal
Open PowerShell or Command Prompt inside `l:\projects\news-collector` and execute:

```powershell
python run.py
```

Upon completion, view your digest:
```powershell
start output/index.html
```

---

## 2. Command Line Arguments Reference

You can customize the collector's behavior using command-line arguments:

| Flag | Full Option | Description | Default |
|------|-------------|-------------|---------|
| `-o` | `--output-dir` | Target directory where HTML files are written | `./output` |
| `-d` | `--date` | Target date to filter by in `YYYY-MM-DD` | Today in `Asia/Manila` (UTC+8) |
| | `--min-words` | Minimum word count required for articles | `300` |
| | `--sports-count` | Number of sports articles to select | `10` |
| | `--world-count` | Number of non-PH world articles to select | `5` |
| | `--general-count` | Number of general news articles to select | `10` |
| `-v` | `--verbose` | Output detailed progress and network requests | `False` |

---

## 3. Common Use Cases

### 3.1 Archiving Digests by Date
If you want to preserve each day's digest in a separate folder instead of overwriting `./output`:
```powershell
python run.py --output-dir ./archive/2026-11-26
```

### 3.2 Fetching Yesterday's News (Early Morning Runs)
If you run the script early in the morning before new articles are published:
```powershell
python run.py --date 2026-11-18
```

### 3.3 Fetching Only Extra-Long In-Depth Articles
If you only want long-form feature articles longer than 600 words:
```powershell
python run.py --min-words 600
```

---

## 4. Scheduling & Daily Automation

### Setting Up a Daily Windows Task
To have Windows automatically update your news digest every day at 7:00 AM:

1. Press `Win + R`, type `taskschd.msc`, and press **Enter** to open **Task Scheduler**.
2. Click **Create Basic Task** in the right-hand panel.
3. Set the Name to: `Daily News Collector`.
4. Trigger: Select **Daily**, and set your preferred time (e.g. `07:00 AM`).
5. Action: Select **Start a program**.
6. Program/script:
   ```text
   L:\projects\news-collector\update_news.bat
   ```
7. Start in (optional):
   ```text
   L:\projects\news-collector
   ```
8. Click **Finish**.

Now, every morning, your news digest will automatically download and be ready for you to read.

---

## 5. Text Sanitation & Curation Rules

The utility strictly applies the following filters:
- **Headliner Biased General News**: Prioritizes hard-news headlines (national news, defense, governance, disaster response, major economic events) and filters out opinion pieces, columns, editorials, long interviews, and gaming/lifestyle reviews.
- **Disclaimers Removed**: Automatically strips the phrase `"Article continues after this advertisement"` along with inline promotional banners, social links, and editorial cross-links.
- **World News Filtering**: Verifies that articles selected for World News make zero mention of `Philippines`, `Philippine`, `Filipino`, `Manila`, or related national terms.
- **Length Ordering**: Every category ranks articles by word count descending, picking the longest qualifying articles of the day.

---

## 6. Running Tests

To verify that the sanitizer, pipeline, generator, and feed parsers are functioning properly:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```
