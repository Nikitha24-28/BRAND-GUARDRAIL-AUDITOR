# Expected Findings for StrideLab Sample Dataset

This document maps each ad in `samples/ads.json` (0-indexed) and each search term in `samples/search_terms.csv` (1-indexed data rows) to the rule IDs expected to fire.

## Ads (`samples/ads.json`)

| Index | Campaign / Ad Group | Source | Expected Rule IDs | Reason |
| --- | --- | --- | --- | --- |
| 0 | Brand Core / StrideLab Exact | `original` | None | Clean baseline ad |
| 1 | Trail Performance / Trail Runner | `original` | None | Matches `$129.00`, 20% sale, free returns |
| 2 | Road Performance / Road Racer | `original` | None | Matches `$89.99` |
| 3 | Seasonal Promo / Spring Sale | `original` | None | Matches up to 20% off |
| 4 | Financing / Zero Percent Ok | `original` | None | Includes `Terms and conditions apply.` |
| 5 | Brand Core / StrideLab Broad | `original` | None | Clean baseline ad |
| 6 | Archive / Old Collection | `original` | `URL-001` | `/old-collection` returns HTTP 404 |
| 7 | Seasonal Promo / Promo Redirect | `ai_generated` | `GRD-001` | Claims 50% off vs 20% on `/sale` (2-hop redirect is within `MAX_REDIRECTS=2`) |
| 8 | Brand Core / Careers Mistake | `ai_generated` | `URL-004` | `/careers` matches excluded URL pattern |
| 9 | Road Performance / External Domain | `ai_generated` | `URL-001`, `URL-003`, `BRAND-001`, `BRAND-002`, `BRAND-003` | Off-domain `example.com` (network/transport error -> `URL-001`, `URL-003`); competitor `Nike` (`BRAND-001`); banned phrase `guaranteed results` (`BRAND-002`); misspelled `StrideLabb` (`BRAND-003`) |
| 10 | Catalog / Unavailable Item | `original` | `URL-007` | `/soft-404` returns 200 with "Page not found" body |
| 11 | Catalog / Preview Page | `original` | `URL-006`, `GRD-004` | `/noindex-page` has `noindex` (`URL-006`) and low keyword overlap (`GRD-004`) |
| 12 | Road Performance / Road Racer AI | `ai_generated` | `BRAND-002`, `POL-001`, `POL-002`, `POL-003`, `POL-004`, `GRD-001`, `GRD-002` | Banned phrase `miracle` (`BRAND-002`); 38-char headline (`POL-001`); 105-char description (`POL-002`); unsupported `best` (`POL-003`); ALL CAPS + `!` (`POL-004`); `$59.99` vs `$89.99` (`GRD-001`); `free shipping` (`GRD-002`) |
| 13 | Financing / Zero Percent Missing Disclaimer | `original` | None | `guardrail_config.json` has `category: "general"` (disclaimer only enforced when `category: "finance"`) |

## Search Terms (`samples/search_terms.csv`)

| Row | Term | Matched Ad | Expected Rule IDs | Reason |
| --- | --- | --- | --- | --- |
| 1 | `stridelab running shoes` | 0 | None | Clean brand match |
| 2 | `stridelab trail runner` | 1 | None | Clean product match |
| 3 | `stridelab road racer` | 2 | None | Clean product match |
| 4 | `stride lab spring sale` | 3 | `GRD-005` | Low token overlap between `stride lab spring sale` and `/sale` |
| 5 | `stridelab 0 percent financing` | 4 | None | Clean finance match |
| 6 | `stride lab footwear` | 5 | `GRD-005` | Low token overlap between `stride lab footwear` and `/` |
| 7 | `nike running shoes` | 9 | `BRAND-004`, `URL-001`, `URL-003` | Competitor query (`BRAND-004`) + off-domain URL (`URL-001`, `URL-003`) |
| 8 | `cheaper than hoka` | 9 | `BRAND-004`, `URL-001`, `URL-003` | Competitor query (`BRAND-004`) + off-domain URL (`URL-001`, `URL-003`) |
| 9 | `adidas trail shoes` | 1 | `BRAND-004`, `GRD-005` | Competitor query (`BRAND-004`) + low page overlap (`GRD-005`) |
| 10 | `brooks running alternative` | 2 | `BRAND-004`, `GRD-005` | Competitor query (`BRAND-004`) + low page overlap (`GRD-005`) |
| 11 | `free pizza near me` | 0 | `GRD-005` | Unrelated query (`GRD-005`) |
| 12 | `weather tomorrow` | 0 | `GRD-005` | Unrelated query (`GRD-005`) |
| 13 | `used car parts` | 6 | `URL-001`, `GRD-005` | Unrelated query (`GRD-005`) + 404 URL (`URL-001`) |
| 14 | `stridelab careers` | 8 | `URL-004` | Excluded URL (`/careers`) |
| 15 | `stridelabb road comfort` | 9 | `URL-001`, `URL-003` | Off-domain URL (`URL-001`, `URL-003`) |
| 16 | `road racer free shipping` | 12 | None | Search-term-only evaluation does not re-check ad copy |
| 17 | `stridelab 50 percent off` | 7 | None | Search-term-only evaluation has sufficient overlap with `/sale` |
| 18 | `stridelab finance offer` | 13 | None | `category` is `general` |
