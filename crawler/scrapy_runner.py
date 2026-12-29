"""Run a Scrapy spider (BeautifulSoup in parse) and store results via Django ORM."""

from __future__ import annotations

from collections import deque
from urllib.parse import urlparse

import scrapy
from django.conf import settings
from scrapy.crawler import CrawlerProcess

from .link_extractor import extract_links, extract_title
from .models import CrawlJob
from .storage import count_job_stats, save_page_and_links


class _LinkCrawlSpider(scrapy.Spider):
    name = "link_crawl"
    custom_settings = {
        "LOG_LEVEL": "INFO",
        "ROBOTSTXT_OBEY": True,
        "CONCURRENT_REQUESTS": 4,
        "DOWNLOAD_TIMEOUT": getattr(settings, "CRAWLER_REQUEST_TIMEOUT", 15),
        "USER_AGENT": getattr(settings, "CRAWLER_USER_AGENT", "WebCrawlerBot/1.0"),
        "ITEM_PIPELINES": {},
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
        self._queue: deque[tuple[str, str, int]] = deque()
        self._visited: set[str] = set()
        self._pages_done = 0

    def start_requests(self):
        self._enqueue(self.seed_url, "", 0)
        yield from self._next_requests()

    def _enqueue(self, url: str, parent: str, depth: int) -> None:
        if url in self._visited:
            return
        if depth > self.max_depth:
            return
        if urlparse(url).netloc != self._allowed_netloc:
            return
        self._visited.add(url)
        self._queue.append((url, parent, depth))

    def _next_requests(self):
        while self._queue and self._pages_done < self.max_pages:
            url, parent, depth = self._queue.popleft()
            yield scrapy.Request(
                url,
                callback=self.parse,
                errback=self.errback,
                cb_kwargs={"parent_url": parent, "depth": depth},
                dont_filter=True,
            )

    def parse(self, response, parent_url: str, depth: int):
        self._pages_done += 1
        job = CrawlJob.objects.get(pk=self.job_id)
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
        if depth < self.max_depth:
            for link in links:
                self._enqueue(link.url, response.url, depth + 1)
        yield from self._next_requests()

    def errback(self, failure):
        request = failure.request
        job = CrawlJob.objects.get(pk=self.job_id)
        save_page_and_links(
            job=job,
            url=request.url,
            parent_url=request.cb_kwargs.get("parent_url", ""),
            depth=request.cb_kwargs.get("depth", 0),
            http_status=None,
            title="",
            links=[],
        )
        yield from self._next_requests()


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
        _LinkCrawlSpider,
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