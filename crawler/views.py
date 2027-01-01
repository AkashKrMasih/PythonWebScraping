import json

from django.conf import settings
from django.contrib import messages
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .auth import is_authenticated, login_required, login_user, logout_user, verify_login
from .models import CrawlJob, CrawledPage, DiscoveredLink
from .scrapy_runner import run_scrapy_crawl


@require_http_methods(["GET", "POST"])
def login_view(request):
    if is_authenticated(request):
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        if verify_login(username, password):
            login_user(request)
            return redirect("dashboard")
        messages.error(request, "Invalid username or password.")

    return render(request, "crawler/login.html")


@require_POST
def logout_view(request):
    logout_user(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")


@login_required
@require_http_methods(["GET", "POST"])
def dashboard_view(request):
    job = None
    form_url = ""
    form_max_depth = "2"
    form_max_pages = "200"

    if request.method == "POST":
        form_url = request.POST.get("url", "").strip()
        form_max_depth = request.POST.get("max_depth", "2")
        form_max_pages = request.POST.get("max_pages", "200")

        if not form_url:
            messages.error(request, "Please enter a URL.")
        else:
            try:
                max_depth_int = int(form_max_depth)
                max_pages_int = int(form_max_pages)
            except ValueError:
                messages.error(request, "Max depth and max pages must be numbers.")
            else:
                job = CrawlJob.objects.create(
                    seed_url=form_url,
                    max_depth=max_depth_int,
                    max_pages=max_pages_int,
                )
                try:
                    run_scrapy_crawl(job)
                    job.refresh_from_db()
                    messages.success(request, "Crawl finished.")
                except Exception as exc:
                    job.refresh_from_db()
                    messages.error(request, f"Crawl failed: {exc}")

    return render(
        request,
        "crawler/dashboard.html",
        {
            "job": job,
            "form_url": form_url,
            "form_max_depth": form_max_depth,
            "form_max_pages": form_max_pages,
        },
    )


@login_required
@require_GET
def seed_list_view(request):
    per_page = getattr(settings, "CRAWLER_JOBS_PER_PAGE", 15)
    queryset = CrawlJob.objects.all().only(
        "pk",
        "seed_url",
        "status",
        "pages_crawled",
        "links_discovered",
        "created_at",
        "finished_at",
    )
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get("page", 1)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return render(
        request,
        "crawler/seed_list.html",
        {
            "page_obj": page_obj,
            "paginator": paginator,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def crawl_start(request):
    """
    GET/POST /crawl/
    Query or JSON body: url (required), max_depth, max_pages
    """
    content_type = getattr(request, "content_type", "") or ""
    if request.method == "POST" and content_type.startswith("application/json"):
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


@login_required
@require_GET
def crawl_status(request, job_id: int):
    job = get_object_or_404(CrawlJob, pk=job_id)
    return JsonResponse(_job_payload(job))


@login_required
@require_GET
def crawl_pages(request, job_id: int):
    job = get_object_or_404(CrawlJob, pk=job_id)
    pages = CrawledPage.objects.filter(job=job).values(
        "url", "parent_url", "depth", "http_status", "title", "crawled_at"
    )[:500]
    return JsonResponse({"job_id": job_id, "pages": list(pages)})


@login_required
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