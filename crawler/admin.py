from django.contrib import admin

from .models import CrawlJob, CrawledPage, DiscoveredLink


class CrawledPageInline(admin.TabularInline):
    model = CrawledPage
    extra = 0
    readonly_fields = ("url", "parent_url", "depth", "http_status", "title", "crawled_at")


class DiscoveredLinkInline(admin.TabularInline):
    model = DiscoveredLink
    extra = 0
    readonly_fields = ("url", "link_text", "discovered_at")


@admin.register(CrawlJob)
class CrawlJobAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "seed_url",
        "status",
        "pages_crawled",
        "links_discovered",
        "created_at",
    )
    list_filter = ("status",)
    inlines = [CrawledPageInline, DiscoveredLinkInline]
    readonly_fields = (
        "status",
        "pages_crawled",
        "links_discovered",
        "error_message",
        "started_at",
        "finished_at",
        "created_at",
    )


@admin.register(CrawledPage)
class CrawledPageAdmin(admin.ModelAdmin):
    list_display = ("url", "job", "depth", "http_status", "crawled_at")
    list_filter = ("job", "depth")


@admin.register(DiscoveredLink)
class DiscoveredLinkAdmin(admin.ModelAdmin):
    list_display = ("url", "job", "source_page", "link_text", "discovered_at")
    list_filter = ("job",)