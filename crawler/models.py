from django.db import models
from django.utils import timezone


class CrawlJob(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    seed_url = models.URLField(max_length=2048)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    max_depth = models.PositiveIntegerField(default=2)
    max_pages = models.PositiveIntegerField(default=200)
    pages_crawled = models.PositiveIntegerField(default=0)
    links_discovered = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"CrawlJob #{self.pk} {self.seed_url} ({self.status})"

    def mark_running(self):
        self.status = self.Status.RUNNING
        self.started_at = timezone.now()
        self.save(update_fields=["status", "started_at"])

    def mark_completed(self, pages_crawled: int, links_discovered: int):
        self.status = self.Status.COMPLETED
        self.pages_crawled = pages_crawled
        self.links_discovered = links_discovered
        self.finished_at = timezone.now()
        self.save(
            update_fields=[
                "status",
                "pages_crawled",
                "links_discovered",
                "finished_at",
            ]
        )

    def mark_failed(self, message: str):
        self.status = self.Status.FAILED
        self.error_message = message[:5000]
        self.finished_at = timezone.now()
        self.save(update_fields=["status", "error_message", "finished_at"])


class CrawledPage(models.Model):
    job = models.ForeignKey(CrawlJob, on_delete=models.CASCADE, related_name="pages")
    url = models.URLField(max_length=2048, db_index=True)
    parent_url = models.URLField(max_length=2048, blank=True)
    depth = models.PositiveSmallIntegerField(default=0)
    http_status = models.PositiveSmallIntegerField(null=True, blank=True)
    title = models.CharField(max_length=512, blank=True)
    crawled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["depth", "url"]
        constraints = [
            models.UniqueConstraint(fields=["job", "url"], name="unique_job_url"),
        ]

    def __str__(self):
        return self.url


class DiscoveredLink(models.Model):
    job = models.ForeignKey(CrawlJob, on_delete=models.CASCADE, related_name="links")
    source_page = models.ForeignKey(
        CrawledPage,
        on_delete=models.CASCADE,
        related_name="outgoing_links",
        null=True,
        blank=True,
    )
    url = models.URLField(max_length=2048, db_index=True)
    link_text = models.CharField(max_length=512, blank=True)
    discovered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["url"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "source_page", "url"],
                name="unique_job_source_url",
            ),
        ]

    def __str__(self):
        return self.url