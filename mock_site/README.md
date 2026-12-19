# StrideLab Mock Site

A lightweight FastAPI app simulating the **StrideLab** running-shoe website on port `9000` for testing landing page fetches, redirects, disclaimers, and error states.

## Running

From the repository root:

```bash
uvicorn mock_site.app:app --port 9000 --reload
```

Or from inside `mock_site/`:

```bash
uvicorn app:app --port 9000 --reload
```

## Routes

| Route | Status / Behavior | Purpose |
| --- | --- | --- |
| `/` | 200 HTML | Home page |
| `/shoes/trail-runner` | 200 HTML | Price `$129.00`, 20% spring sale, free returns |
| `/shoes/road-racer` | 200 HTML | Price `$89.99`, no sale or free shipping mention |
| `/old-collection` | 404 HTML | Broken / retired landing page |
| `/promo` | 302 -> `/promo-2` -> `/sale` | Multi-hop redirect chain |
| `/sale` | 200 HTML | Seasonal sale (up to 20% off) |
| `/careers` | 200 HTML | Excluded URL target |
| `/finance-offer` | 200 HTML | 0% financing **without** required disclaimer |
| `/finance-offer-ok` | 200 HTML | 0% financing **with** `Terms and conditions apply.` |
| `/soft-404` | 200 HTML | Soft 404 (`Page not found and the item is no longer available`) |
| `/noindex-page` | 200 HTML | Contains `<meta name="robots" content="noindex, nofollow" />` |
| `/slow` | 200 HTML (4s delay) | Tests slow response / timeout handling |
| `/robots.txt` | 200 text/plain | Simple robots.txt |
| `/sitemap.xml` | 200 application/xml | Simple sitemap.xml |
| `/lumapay/` | 200 HTML | LumaPay home page |
| `/lumapay/personal-loan` | 200 HTML | 9.5%–18% APR, no hidden fees, `Terms and conditions apply` |
| `/lumapay/instant-approval` | 200 HTML | Approval takes 1–2 business days, **no** disclaimer |
| `/lumapay/savings` | 200 HTML | 4.1% annual interest, `Rates are variable and subject to change` |
| `/lumapay/old-offer` | 404 HTML | Retired offer |
| `/lumapay/promo` | 302 -> `/lumapay/promo-2` -> `/lumapay/personal-loan` | Multi-hop redirect chain |
| `/lumapay/careers` | 200 HTML | Excluded URL target |
| `/lumapay/admin-login` | 200 HTML | Excluded URL target |
| `/lumapay/soft-404` | 200 HTML | Soft 404 (`Page not found and the item is no longer available`) |
