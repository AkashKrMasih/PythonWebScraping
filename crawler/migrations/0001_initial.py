# Generated manually for initial schema

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="CrawlJob",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("seed_url", models.URLField(max_length=2048)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Pending"),
                            ("running", "Running"),
                            ("completed", "Completed"),
                            ("failed", "Failed"),
                        ],
                        db_index=True,
                        default="pending",
                        max_length=20,
                    ),
                ),
                ("max_depth", models.PositiveIntegerField(default=2)),
                ("max_pages", models.PositiveIntegerField(default=200)),
                ("pages_crawled", models.PositiveIntegerField(default=0)),
                ("links_discovered", models.PositiveIntegerField(default=0)),
                ("error_message", models.TextField(blank=True)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="CrawledPage",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("url", models.URLField(db_index=True, max_length=2048)),
                ("parent_url", models.URLField(blank=True, max_length=2048)),
                ("depth", models.PositiveSmallIntegerField(default=0)),
                ("http_status", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("title", models.CharField(blank=True, max_length=512)),
                ("crawled_at", models.DateTimeField(auto_now_add=True)),
                (
                    "job",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="pages",
                        to="crawler.crawljob",
                    ),
                ),
            ],
            options={
                "ordering": ["depth", "url"],
            },
        ),
        migrations.CreateModel(
            name="DiscoveredLink",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("url", models.URLField(db_index=True, max_length=2048)),
                ("link_text", models.CharField(blank=True, max_length=512)),
                ("discovered_at", models.DateTimeField(auto_now_add=True)),
                (
                    "job",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="links",
                        to="crawler.crawljob",
                    ),
                ),
                (
                    "source_page",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="outgoing_links",
                        to="crawler.crawledpage",
                    ),
                ),
            ],
            options={
                "ordering": ["url"],
            },
        ),
        migrations.AddConstraint(
            model_name="crawledpage",
            constraint=models.UniqueConstraint(
                fields=("job", "url"), name="unique_job_url"
            ),
        ),
        migrations.AddConstraint(
            model_name="discoveredlink",
            constraint=models.UniqueConstraint(
                fields=("job", "source_page", "url"), name="unique_job_source_url"
            ),
        ),
    ]