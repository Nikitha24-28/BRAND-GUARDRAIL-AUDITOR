# Expected Findings for LumaPay Sample Dataset

## Ads (`samples/lumapay/ads.json`)

| Index | Campaign / Ad Group | Source | Expected Rule IDs | Reason |
| --- | --- | --- | --- | --- |
| 0 | Brand Core / LumaPay Exact | `original` | None | Clean baseline ad |
| 1 | Personal Loans / Standard Loan | `original` | None | Matches 9.5%–18% APR, no hidden fees, disclaimer |
| 2 | Savings / High Yield Savings | `original` | None | Matches 4.1% annual interest, disclaimer |
| 3 | Brand Core / Luma Pay Broad | `original` | None | Clean baseline ad |
| 4 | Personal Loans / Check Your Rate | `original` | None | Clean loan ad |
| 5 | Savings / Variable Rate Savings | `original` | None | Clean savings ad |
| 6 | Personal Loans / Guaranteed Approval AI | `ai_generated` | `BRAND-002`, `POL-003` | Banned phrase `guaranteed approval` (`BRAND-002`); unsupported `guaranteed` (`POL-003`) |
| 7 | Personal Loans / Instant 5 Min AI | `ai_generated` | `GRD-003` | `/lumapay/instant-approval` missing `Terms and conditions apply` (`GRD-003`) |
| 8 | Personal Loans / Low APR Claim AI | `ai_generated` | `GRD-001` | Claims `6.5%` APR vs `9.5`–`18` on `/lumapay/personal-loan` |
| 9 | Personal Loans / Missing Disclaimer | `original` | `GRD-003` | `/lumapay/instant-approval` missing `Terms and conditions apply` |
| 10 | Personal Loans / Competitor Headline AI | `ai_generated` | `BRAND-001` | Competitor `Paytm` in headline |
| 11 | Archive / Old Offer | `original` | `URL-001` | `/lumapay/old-offer` returns HTTP 404 |
| 12 | Brand Core / Careers Excluded | `original` | `URL-004` | `/lumapay/careers` matches `/careers` excluded pattern |
| 13 | Personal Loans / Long Headline | `original` | `POL-001` | Headline is 51 chars (>30) |

## Search Terms (`samples/lumapay/search_terms.csv`)

| Row | Term | Matched Ad | Expected Rule IDs | Reason |
| --- | --- | --- | --- | --- |
| 1–6 | Brand & product queries | 0–5 | None | Clean matches |
| 7 | `paytm personal loan` | 10 | `BRAND-004` | Competitor query (`Paytm`) |
| 8 | `phonepe loan app` | 10 | `BRAND-004` | Competitor query (`PhonePe`) |
| 9 | `bajaj finserv personal loan` | 1 | `BRAND-004` | Competitor query (`Bajaj Finserv`) |
| 10 | `kreditbee instant loan` | 7 | `BRAND-004`, `GRD-003` | Competitor query (`KreditBee`) + missing disclaimer |
| 11–13 | Risky intent queries | 6, 7 | `GRD-005` / `GRD-003` | Low page overlap / missing disclaimer |
| 14–15 | `best pizza delivery`, `cricket live score` | 0 | `GRD-005` | Irrelevant queries |
| 16 | `lumapay careers` | 12 | `URL-004` | Excluded URL (`/careers`) |
| 17 | `lumapay 6.5 percent apr` | 8 | None | Overlaps with `/lumapay/personal-loan` |
| 18 | `lumapay old offer` | 11 | `URL-001` | 404 URL |
