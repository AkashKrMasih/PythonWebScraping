"""Run a Scrapy spider (BeautifulSoup in parse) and store results via Django ORM."""

from __future__ import annotations

from urllib.parse import urlparse

import scrapy
from django.conf import settings
from scrapy.crawler import CrawlerProcess

from .link_extractor import extract_links, extract_title
from .models import CrawlJob
from .storage import count_job_stats, save_page_and_links


class LinkCrawlSpider(scrapy.Spider):
    name = "link_crawl"

    custom_settings = {
        "LOG_LEVEL": "INFO",
        "ROBOTSTXT_OBEY": True,
        "CONCURRENT_REQUESTS": 4,
        "DOWNLOAD_TIMEOUT": getattr(settings, "CRAWLER_REQUEST_TIMEOUT", 15),
        "USER_AGENT": getattr(settings, "CRAWLER_USER_AGENT", "WebCrawlerBot/1.0"),
    }

    def __init__(
        self,
        job_id: int,
        seed_url: str,
        max_depth: int,
        max_pages: int,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.job_id = job_id
        self.seed_url = seed_url
        self.max_depth = max_depth
        self.max_pages = max_pages
        self._allowed_netloc = urlparse(seed_url).netloc
        self._seen_urls: set[str] = set()
        self._pages_done = 0

    def start_requests(self):
        yield scrapy.Request(
            self.seed_url,
            callback=self.parse,
            errback=self.errback,
            meta={"parent_url": "", "depth": 0},
            dont_filter=True,
        )

    def _should_follow(self, url: str, depth: int) -> bool:
        if url in self._seen_urls:
            return False
        if depth > self.max_depth:
            return False
        if urlparse(url).netloc != self._allowed_netloc:
            return False
        if self._pages_done >= self.max_pages:
            return False
        self._seen_urls.add(url)
        return True

    def parse(self, response):
        self._pages_done += 1
        job = CrawlJob.objects.get(pk=self.job_id)
        depth = response.meta["depth"]
        parent_url = response.meta.get("parent_url", "")

        links = extract_links(response.url, response.text)
        title = extract_title(response.text)
        save_page_and_links(
            job=job,
            url=response.url,
            parent_url=parent_url,
            depth=depth,
            http_status=response.status,
            title=title,
            links=links,
        )

        if self._pages_done >= self.max_pages or depth >= self.max_depth:
            return

        for link in links:
            if self._should_follow(link.url, depth + 1):
                yield scrapy.Request(
                    link.url,
                    callback=self.parse,
                    errback=self.errback,
                    meta={"parent_url": response.url, "depth": depth + 1},
                    dont_filter=True,
                )

    def errback(self, failure):
        if self._pages_done >= self.max_pages:
            return
        request = failure.request
        self._pages_done += 1
        job = CrawlJob.objects.get(pk=self.job_id)
        save_page_and_links(
            job=job,
            url=request.url,
            parent_url=request.meta.get("parent_url", ""),
            depth=request.meta.get("depth", 0),
            http_status=None,
            title="",
            links=[],
        )


def run_scrapy_crawl(
    job: CrawlJob,
    *,
    max_depth: int | None = None,
    max_pages: int | None = None,
) -> CrawlJob:
    depth = max_depth if max_depth is not None else job.max_depth
    pages = max_pages if max_pages is not None else job.max_pages
    job.mark_running()

    process = CrawlerProcess()
    process.crawl(
        LinkCrawlSpider,
        job_id=job.pk,
        seed_url=job.seed_url,
        max_depth=depth,
        max_pages=pages,
    )
    try:
        process.start()
        pages_crawled, links_discovered = count_job_stats(job)
        job.mark_completed(pages_crawled, links_discovered)
    except Exception as exc:
        job.mark_failed(str(exc))
        raise
    job.refresh_from_db()
    return job