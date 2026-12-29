import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods

from .models import CrawlJob, CrawledPage, DiscoveredLink
from .scrapy_runner import run_scrapy_crawl


@require_http_methods(["GET", "POST"])
def crawl_start(request):
    """
    GET/POST /crawl/
    Query or JSON body: url (required), max_depth, max_pages
    Performs crawl synchronously and returns job summary.
    """
    if request.method == "POST":
        try:
            body = json.loads(request.body.decode() or "{}")
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON body"}, status=400)
        seed_url = body.get("url") or body.get("seed_url")
        max_depth = body.get("max_depth")
        max_pages = body.get("max_pages")
    else:
        seed_url = request.GET.get("url") or request.GET.get("seed_url")
        max_depth = request.GET.get("max_depth")
        max_pages = request.GET.get("max_pages")

    if not seed_url:
        return JsonResponse(
            {
                "error": "Missing required parameter: url",
                "example": "/crawl/?url=https://example.com",
            },
            status=400,
        )

    try:
        max_depth_int = int(max_depth) if max_depth is not None else 2
        max_pages_int = int(max_pages) if max_pages is not None else 200
    except (TypeError, ValueError):
        return JsonResponse({"error": "max_depth and max_pages must be integers"}, status=400)

    job = CrawlJob.objects.create(
        seed_url=seed_url,
        max_depth=max_depth_int,
        max_pages=max_pages_int,
    )
    try:
        run_scrapy_crawl(job)
    except Exception as exc:
        job.refresh_from_db()
        return JsonResponse(
            {
                "job_id": job.pk,
                "status": job.status,
                "error": str(exc),
                "detail": job.error_message,
            },
            status=500,
        )

    return JsonResponse(_job_payload(job))


@require_GET
def crawl_status(request, job_id: int):
    job = get_object_or_404(CrawlJob, pk=job_id)
    return JsonResponse(_job_payload(job))


@require_GET
def crawl_pages(request, job_id: int):
    job = get_object_or_404(CrawlJob, pk=job_id)
    pages = CrawledPage.objects.filter(job=job).values(
        "url", "parent_url", "depth", "http_status", "title", "crawled_at"
    )[:500]
    return JsonResponse({"job_id": job_id, "pages": list(pages)})


@require_GET
def crawl_links(request, job_id: int):
    job = get_object_or_404(CrawlJob, pk=job_id)
    links = DiscoveredLink.objects.filter(job=job).values(
        "url", "link_text", "discovered_at", "source_page_id"
    )[:2000]
    return JsonResponse({"job_id": job_id, "links": list(links)})


def _job_payload(job: CrawlJob) -> dict:
    return {
        "job_id": job.pk,
        "seed_url": job.seed_url,
        "status": job.status,
        "pages_crawled": job.pages_crawled,
        "links_discovered": job.links_discovered,
        "max_depth": job.max_depth,
        "max_pages": job.max_pages,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
        "error": job.error_message or None,
    }