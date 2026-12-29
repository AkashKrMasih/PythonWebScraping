#!/usr/bin/env python3
"""
Web crawler script for manual runs or crontab.

Examples:
  python scripts/run_crawler.py --url https://example.com
  python scripts/run_crawler.py --url https://example.com --max-depth 3 --max-pages 100

Crontab (daily at 2am):
  0 2 * * * cd /home/local/webcrawler && /path/to/python scripts/run_crawler.py --url https://example.com >> /var/log/webcrawler.log 2>&1
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "crawler_project.settings")


def main() -> int:
    parser = argparse.ArgumentParser(description="Crawl a seed URL and store links in the database.")
    parser.add_argument("--url", required=True, help="Seed URL to start crawling")
    parser.add_argument("--max-depth", type=int, default=2, help="Maximum link depth from seed")
    parser.add_argument("--max-pages", type=int, default=200, help="Maximum pages to fetch")
    args = parser.parse_args()

    import django

    django.setup()

    from crawler.models import CrawlJob
    from crawler.scrapy_runner import run_scrapy_crawl

    job = CrawlJob.objects.create(
        seed_url=args.url,
        max_depth=args.max_depth,
        max_pages=args.max_pages,
    )
    print(f"Started crawl job #{job.pk} for {args.url}")
    try:
        run_scrapy_crawl(job, max_depth=args.max_depth, max_pages=args.max_pages)
    except Exception as exc:
        job.refresh_from_db()
        print(f"Job #{job.pk} failed: {exc}", file=sys.stderr)
        if job.error_message:
            print(job.error_message, file=sys.stderr)
        return 1

    job.refresh_from_db()
    print(
        f"Job #{job.pk} {job.status}: "
        f"{job.pages_crawled} pages, {job.links_discovered} links stored."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())