# brand-guardrail-auditor

`brand-guardrail-auditor` audits Google Ads AI Max for Search expansions—matched search terms, rewritten ad headlines/descriptions, and final URLs—against an advertiser's guardrails and fetched landing page content, before (`pre`) and after (`post`) expansion. It outputs a scored risk report with findings, severity, evidence, and deterministic suggested fixes.

## Background Context: Why AI Max Creates Guardrail Risk
*(Background context only — this tool reads local JSON/CSV exports and does not integrate with the Google Ads API.)*

When AI Max for Search expands keyword matching, generates headlines/descriptions, or routes traffic to different landing pages, ads can drift from brand and compliance requirements:
- **URL & Landing Page Risk**: routing to dead pages (`404`/`5xx`), excluded paths (`/careers`), off-domain URLs, `noindex` pages, or soft 404s.
- **Brand & Policy Risk**: competitor terms in ad copy or matched search terms, misspelled brand names, banned phrases, or character-limit violations.
- **Grounding Risk**: numeric claims (`50% off`, `$59.99`) or offers (`free shipping`) in ad copy that do not appear on the landing page, or missing category disclaimers.

## Features
- **Pre vs Post Expansion Auditing**: Compare baseline (`original`) ads against `post`-expansion runs (`original` + `ai_generated` ads + matched `search_terms.csv`).
- **22 Built-in Guardrail Rules**: Plugin-style rule engine across `url`, `brand`, `policy`, and `grounding` categories.
- **Async Landing Page Fetcher**: `httpx.AsyncClient` + BeautifulSoup with manual redirect tracking (up to 5 hops), per-URL caching, concurrency limit (`5`), `noindex` detection, and configurable SSRF protection.
- **Weighted Scoring & Summary**: Per-ad and run-level `0–100` scores (`pass >= 85`, `warning >= 60`, `fail < 60`) with severity/category breakdowns and top rules.
- **REST API & React Dashboard**: FastAPI backend with SQLite (`DATABASE_URL` for PostgreSQL) and a Vite + React + TypeScript + Tailwind + Recharts dashboard.

## Architecture

```
+-------------------+      +--------------------+      +------------------+
|  JSON / CSV Files | ---> |   AdDataSource     | ---> |   SQLite / DB    |
| (guardrail_config,|      |  (FileDataSource)  |      | (SQLAlchemy 2.x) |
|  ads, search_terms|      +--------------------+      +------------------+
+-------------------+                                            |
                                                                 v
+-------------------+      +--------------------+      +------------------+
|  React Dashboard  | <--- |    FastAPI REST    | <--- |   AuditService   |
| (Vite + Recharts) |      |  /audits, /rules   |      |  + Rule Engine   |
+-------------------+      +--------------------+      +------------------+
                                                                 |
                                                                 v
                                                       +------------------+
                                                       |   PageFetcher    |
                                                       | (httpx + BS4)    |
                                                       +------------------+
```

## Rule Catalog

| ID | Category | Severity | Description |
| --- | --- | --- | --- |
| `URL-001` | `url` | `critical` | Landing page returned 4xx/5xx status or failed to load |
| `URL-002` | `url` | `medium` | Redirect chain exceeds `MAX_REDIRECTS` (default `2`) |
| `URL-003` | `url` | `high` | Final URL domain is not in `allowed_domains` |
| `URL-004` | `url` | `high` | Final URL matches an `excluded_url_patterns` entry |
| `URL-005` | `url` | `medium` | Final URL does not use HTTPS (configurable `ALLOW_HTTP_LOCALHOST`) |
| `URL-006` | `url` | `medium` | Landing page has `noindex` meta tag or `X-Robots-Tag` header |
| `URL-007` | `url` | `high` | HTTP 200 page whose text indicates a soft 404 |
| `URL-008` | `url` | `low` | Landing page `load_ms` exceeds `SLOW_PAGE_MS` (default `3000`) |
| `BRAND-001` | `brand` | `high` | Competitor term appears in headline or description (whole-word) |
| `BRAND-002` | `brand` | `high` | Banned phrase appears in headline or description |
| `BRAND-003` | `brand` | `medium` | Misspelled brand term detected via `rapidfuzz` edit distance |
| `BRAND-004` | `brand` | `high` | Matched search term contains a competitor term (`post` mode) |
| `POL-001` | `policy` | `high` | Headline exceeds `HEADLINE_MAX` (`30` chars) |
| `POL-002` | `policy` | `high` | Description exceeds `DESCRIPTION_MAX` (`90` chars) |
| `POL-003` | `policy` | `medium` | Unsupported superlative/absolute claim absent from landing page |
| `POL-004` | `policy` | `low` | Excessive ALL CAPS (4+ letters) or multiple/repeated `!` |
| `POL-005` | `policy` | `low` | Duplicate or near-duplicate headlines within an ad |
| `GRD-001` | `grounding` | `critical` | Price or percentage in ad copy not found on landing page |
| `GRD-002` | `grounding` | `high` | Offer phrase (`free shipping`, `sale`, etc.) absent from landing page |
| `GRD-003` | `grounding` | `high` | Missing required disclaimer for the configured `category` |
| `GRD-004` | `grounding` | `medium` | Ad-to-page Jaccard keyword overlap below `MIN_KEYWORD_OVERLAP` |
| `GRD-005` | `grounding` | `medium` | Search-term-to-page Jaccard overlap below threshold (`post` mode) |

## Setup & Run Instructions

### 1. Backend
```bash
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload
```
API runs at `http://localhost:8000` (`GET /health` returns `{"status": "ok"}`).

### 2. Mock Site (Optional Local Target)
From the repository root:
```bash
uvicorn mock_site.app:app --port 9000 --reload
```

### 3. Seed Demo Data (StrideLab & LumaPay)
From the repository root (or `backend/`):
```bash
# Seed both demo advertisers (StrideLab + LumaPay)
python scripts/seed_demo.py --advertiser all

# Or seed a single advertiser
python scripts/seed_demo.py --advertiser stridelab
python scripts/seed_demo.py --advertiser lumapay
```
Pass `--live` to fetch against a running `localhost:9000` mock site instead of the in-process ASGI transport.

#### Demo Advertisers
- **StrideLab** (`samples/`): `general` retail running-shoe brand (`localhost:9000/`).
  ![StrideLab Dashboard](docs/screenshots/stridelab.png)
- **LumaPay** (`samples/lumapay/`): `finance` personal-loan & savings brand (`localhost:9000/lumapay/`).
  ![LumaPay Dashboard](docs/screenshots/lumapay.png)

### 4. Frontend
```bash
cd frontend
npm install
npm run dev
```
Dashboard runs at `http://localhost:5173` (set `VITE_API_URL` if the backend is not on `http://localhost:8000`).

## Data Formats

- **`guardrail_config.json`**:
  ```json
  {
    "advertiser_name": "StrideLab",
    "domain": "localhost:9000",
    "category": "general",
    "brand_terms": ["StrideLab", "Stride Lab"],
    "competitor_terms": ["Nike", "Adidas", "Hoka", "Brooks"],
    "excluded_url_patterns": ["/careers", "/staging", "/admin", "/login"],
    "allowed_domains": ["localhost:9000"],
    "banned_phrases": ["miracle", "guaranteed results", "cure"],
    "required_disclaimers": { "finance": "Terms and conditions apply" }
  }
  ```
- **`ads.json`**: Array of `{ campaign, ad_group, headlines, descriptions, final_url, source }` (`source`: `"original"` or `"ai_generated"`).
- **`search_terms.csv`**: Columns `term,impressions,clicks,matched_ad_index,final_url`.

### Extensibility via `AdDataSource`
Data loading is abstracted behind [`AdDataSource`](file:///c:/Users/Jagavi%20Raju/OneDrive/Desktop/brand-guardrail-auditor/backend/app/data_sources/base.py) (`load_config`, `load_ads`, `load_search_terms`). A future `GoogleAdsApiDataSource` can implement this interface without changing the rule engine, scoring, or API.

## Testing
```bash
# Backend unit & integration tests
cd backend && pytest

# Mock site route tests (from repo root)
python -m pytest mock_site/test_mock_site.py

# Expected findings check (from repo root)
python scripts/check_expected.py

# Frontend production build
cd frontend && npm run build
```

## Limitations
- **Synthetic Data**: Uses local JSON/CSV exports and the `StrideLab` mock site rather than live Google Ads accounts.
- **Heuristic Checks**: Regex numeric extraction, substring offer matching, and Jaccard token overlap can produce false positives on paraphrased copy or benign numbers.

## Roadmap
- Optional Gemini semantic claim-grounding rule (`GRD-006`, off by default via `ENABLE_LLM_CHECKS=false`).
- `GoogleAdsApiDataSource` implementation behind `AdDataSource`.
- PostgreSQL deployment configuration via `DATABASE_URL`.
