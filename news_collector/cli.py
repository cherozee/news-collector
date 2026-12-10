import argparse
from datetime import datetime
import logging
import os
import sys
from typing import List

from news_collector.generator import generate_site
from news_collector.models import Article
from news_collector.pipeline import (
    filter_and_select_articles,
    get_philippines_today,
    PHILIPPINES_TZ,
)
from news_collector.sources import InquirerSource, ManilaTimesSource, PhilstarSource

logger = logging.getLogger("news_collector")


def setup_logging(verbose: bool = False):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="[%(asctime)s] %(levelname)s - %(message)s",
        datefmt="%H:%M:%S",
    )


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Local utility to fetch, filter, sanitize, and curate daily news from Inquirer, Philstar, and Manila Times."
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="./output",
        help="Directory to save generated HTML files (default: ./output)",
    )
    parser.add_argument(
        "--date",
        "-d",
        default=None,
        help="Target publication date in YYYY-MM-DD (default: today in Philippine time)",
    )
    parser.add_argument(
        "--min-words",
        type=int,
        default=300,
        help="Minimum word count filter (default: 300)",
    )
    parser.add_argument(
        "--sports-count",
        type=int,
        default=10,
        help="Number of sports articles to select (default: 10)",
    )
    parser.add_argument(
        "--world-count",
        type=int,
        default=5,
        help="Number of non-PH world news articles to select (default: 5)",
    )
    parser.add_argument(
        "--general-count",
        type=int,
        default=10,
        help="Number of general news articles to select (default: 10)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose debug logging",
    )
    return parser.parse_args()


def run_collector(
    output_dir: str = "./output",
    target_date_str: str = None,
    min_words: int = 300,
    sports_count: int = 10,
    world_count: int = 5,
    general_count: int = 10,
    verbose: bool = False,
) -> int:
    setup_logging(verbose)

    # 1. Determine target date
    if target_date_str:
        try:
            target_date = datetime.strptime(target_date_str, "%Y-%m-%d").date()
        except ValueError:
            logger.error(f"Invalid date format '{target_date_str}'. Expected YYYY-MM-DD.")
            return 1
    else:
        target_date = get_philippines_today()

    logger.info(f"Target date (Asia/Manila): {target_date.strftime('%Y-%m-%d')}")
    logger.info(f"Filtering criteria: Length > {min_words} words")
    logger.info(f"Targets: {sports_count} Sports, {world_count} World (Non-PH), {general_count} General news")

    # 2. Collect from all 3 publications
    sources = [
        InquirerSource(),
        PhilstarSource(),
        ManilaTimesSource(),
    ]

    collected_raw: List[Article] = []
    for source in sources:
        logger.info(f"Scanning feeds for {source.name}...")
        try:
            arts = source.collect_all_candidates(target_date)
            logger.info(f"  -> Found {len(arts)} candidate articles from {source.name}")
            collected_raw.extend(arts)
        except Exception as e:
            logger.error(f"  -> Error collecting from {source.name}: {e}")

    logger.info(f"Total raw candidates fetched: {len(collected_raw)}")

    # 3. Filter, sanitize & select top longest
    curated = filter_and_select_articles(
        collected_raw,
        target_date=target_date,
        min_words=min_words,
        sports_count=sports_count,
        world_count=world_count,
        general_count=general_count,
    )

    sports = curated["sports"]
    world = curated["world"]
    general = curated["general"]

    logger.info(f"Selected {len(sports)} Sports articles (longest):")
    for i, a in enumerate(sports, 1):
        logger.info(f"  {i}. [{a.publication}] ({a.word_count} words) {a.title[:60]}")

    logger.info(f"Selected {len(world)} World News articles (non-PH, longest):")
    for i, a in enumerate(world, 1):
        logger.info(f"  {i}. [{a.publication}] ({a.word_count} words) {a.title[:60]}")

    logger.info(f"Selected {len(general)} General News articles (longest):")
    for i, a in enumerate(general, 1):
        logger.info(f"  {i}. [{a.publication}] ({a.word_count} words) {a.title[:60]}")

    # 4. Generate HTML files
    created_files = generate_site(curated, output_dir=output_dir, target_date=target_date)
    index_file = os.path.abspath(os.path.join(output_dir, "index.html"))

    logger.info(f"Successfully generated {len(created_files)} HTML files in '{output_dir}'.")
    logger.info(f"Open in your browser: file:///{index_file.replace(os.sep, '/')}")
    return 0


def main():
    args = parse_arguments()
    sys.exit(
        run_collector(
            output_dir=args.output_dir,
            target_date_str=args.date,
            min_words=args.min_words,
            sports_count=args.sports_count,
            world_count=args.world_count,
            general_count=args.general_count,
            verbose=args.verbose,
        )
    )


if __name__ == "__main__":
    main()
