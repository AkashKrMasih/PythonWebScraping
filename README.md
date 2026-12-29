# Webcrawler (Django + Scrapy + BeautifulSoup)

Crawls pages from a seed URL, extracts every link on each page with **BeautifulSoup**, fetches pages with **Scrapy**, and stores results in **SQLite** (via Django).

## Setup

```bash
cd /home/local/webcrawler
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py createsuperuser   # optional, for /admin/
```

## Run Django

```bash
python3 manage.py runserver
```

### HTTP API

| Endpoint | Description |
|----------|-------------|
| `GET/POST /crawl/?url=https://example.com` | Start crawl (`max_depth`, `max_pages` optional) |
| `GET /crawl/<job_id>/` | Job status |
| `GET /crawl/<job_id>/pages/` | Crawled pages |
| `GET /crawl/<job_id>/links/` | All discovered URLs |

POST body example:

```json
{"url": "https://example.com", "max_depth": 2, "max_pages": 50}
```

## Cron / manual script

```bash
python3 scripts/run_crawler.py --url https://example.com --max-depth 2 --max-pages 200
```

Crontab example:

```cron
0 2 * * * cd /home/local/webcrawler && /usr/bin/python3 scripts/run_crawler.py --url https://example.com >> /tmp/webcrawler.log 2>&1
```

## Data model

- **CrawlJob** — one crawl run (seed URL, status, counts)
- **CrawledPage** — each fetched page (URL, depth, title, status)
- **DiscoveredLink** — each `<a href>` found on a page

Crawls stay on the **same host** as the seed URL and respect `robots.txt` (Scrapy `ROBOTSTXT_OBEY`).