"""Persist crawl results to the database."""

from __future__ import annotations

from django.db import transaction

from .link_extractor import ExtractedLink
from .models import CrawlJob, CrawledPage, DiscoveredLink


@transaction.atomic
def save_page_and_links(
    job: CrawlJob,
    url: str,
    parent_url: str,
    depth: int,
    http_status: int | None,
    title: str,
    links: list[ExtractedLink],
) -> CrawledPage:
    page, _created = CrawledPage.objects.update_or_create(
        job=job,
        url=url,
        defaults={
            "parent_url": parent_url or "",
            "depth": depth,
            "http_status": http_status,
            "title": title,
        },
    )
    for link in links:
        DiscoveredLink.objects.update_or_create(
            job=job,
            source_page=page,
            url=link.url,
            defaults={"link_text": link.text},
        )
    return page


def count_job_stats(job: CrawlJob) -> tuple[int, int]:
    pages = CrawledPage.objects.filter(job=job).count()
    links = DiscoveredLink.objects.filter(job=job).count()
    return pages, links