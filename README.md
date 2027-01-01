# Webcrawler (Django + Scrapy + BeautifulSoup)

Crawls pages from a seed URL, extracts every link on each page with **BeautifulSoup**, fetches pages with **Scrapy**, and stores results in **SQLite** (via Django).

## Setup

```bash
cd /home/local/webcrawler
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
cp login_credentials.example.json login_credentials.json   # edit username/password
python3 manage.py migrate
```

## Login

Credentials are read from **`login_credentials.json`** in the project root:

```json
{
  "username": "admin",
  "password": "changeme"
}
```

Start the server and open **http://127.0.0.1:8000/** — sign in, then use the dashboard to enter a seed URL and run a crawl.

There is **no Django admin**; the UI is custom HTML only.

## Run Django

```bash
python3 manage.py runserver
```

| Page | URL |
|------|-----|
| Login | `/` or `/login/` |
| Crawl dashboard | `/dashboard/` (requires session login) |
| Seed URL list | `/seeds/` (paginated, 15 per page) |

### JSON API (session login required)

Log in via the browser first, then use the same session cookie for API calls.

| Endpoint | Description |
|----------|-------------|
| `GET/POST /crawl/?url=https://example.com` | Start crawl (`max_depth`, `max_pages` optional) |
| `GET /crawl/<job_id>/` | Job status |
| `GET /crawl/<job_id>/pages/` | Crawled pages |
| `GET /crawl/<job_id>/links/` | All discovered URLs |

## Cron / manual script

The CLI script does not use web login; it talks to the database directly.

```bash
python3 scripts/run_crawler.py --url https://example.com --max-depth 2 --max-pages 200
```

## Data model

- **CrawlJob** — one crawl run (seed URL, status, counts)
- **CrawledPage** — each fetched page (URL, depth, title, status)
- **DiscoveredLink** — each `<a href>` found on a page

Crawls stay on the **same host** as the seed URL and respect `robots.txt` (Scrapy `ROBOTSTXT_OBEY`).