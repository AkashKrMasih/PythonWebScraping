from django.urls import path

from . import views

urlpatterns = [
    path("crawl/", views.crawl_start, name="crawl_start"),
    path("crawl/<int:job_id>/", views.crawl_status, name="crawl_status"),
    path("crawl/<int:job_id>/pages/", views.crawl_pages, name="crawl_pages"),
    path("crawl/<int:job_id>/links/", views.crawl_links, name="crawl_links"),
]