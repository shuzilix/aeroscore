# AeroScore

Scoring engine that evaluates aerospace documentation sites on how **agent-ready** they are, based on the [AFDocs spec](https://agentdocsspec.com/spec/).

## Quick start

```bash
pip install httpx beautifulsoup4
python score.py --site ntrs.nasa.gov
```

Results are printed to stdout and written to `output/{site}.json`.

## Scoring

| Check | ID | Max pts |
|---|---|---|
| Auth gate detection | `auth-gate-detection` | 20 |
| llms.txt exists | `llms-txt-exists` | 10 |
| llms.txt size | `llms-txt-size` | 5 |
| llms.txt links resolve | `llms-txt-links-resolve` | 5 |
| Rendering strategy | `rendering-strategy` | 15 |
| HTML page size | `page-size-html` | 15 |
| Markdown URL support | `markdown-url-support` | 10 |
| HTTP status codes | `http-status-codes` | 3 |
| Redirect behavior | `redirect-behavior` | 2 |
| Cache header hygiene | `cache-header-hygiene` | 5 |
| PDF heaviness | `pdf-heaviness` | 10 |
| **Total** | | **100** |

### Grades

| Grade | Score |
|---|---|
| A | 85–100 |
| B | 70–84 |
| C | 50–69 |
| D | 30–49 |
| F | 0–29 |

## Structure

```
score.py                  # CLI entry point
scorer.py                 # orchestrates checks, writes output
models.py                 # CheckResult and SiteScore dataclasses
checks/
  auth_gate.py
  llms_txt.py
  rendering_strategy.py
  page_size.py
  markdown_url.py
  url_stability.py
  cache_headers.py
  pdf_heaviness.py
output/                   # JSON score files written here
```
