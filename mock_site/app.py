"""Mock StrideLab running-shoe website for testing landing page audits."""

import asyncio
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response

app = FastAPI(title="StrideLab Mock Site")


def _render_page(
    title: str,
    h1: str,
    paragraphs: list[str],
    extra_head: str = "",
) -> str:
    body = "\n".join(f"    <p>{p}</p>" for p in paragraphs)
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>{title}</title>
{extra_head}
  </head>
  <body>
    <h1>{h1}</h1>
{body}
  </body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    """StrideLab home page."""
    html = _render_page(
        title="StrideLab | Performance Running Shoes",
        h1="Run Further with StrideLab",
        paragraphs=[
            "StrideLab designs lightweight running shoes engineered for road and trail athletes.",
            "Explore our latest seasonal collection with responsive cushioning and durable outsoles.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/shoes/trail-runner", response_class=HTMLResponse)
def trail_runner() -> HTMLResponse:
    """Trail Runner product page with price, spring sale, and free returns."""
    html = _render_page(
        title="StrideLab Trail Runner | $129.00",
        h1="StrideLab Trail Runner",
        paragraphs=[
            "Built for rugged terrain, the StrideLab Trail Runner is priced at $129.00.",
            "Take advantage of our 20 percent spring sale on selected trail gear this month.",
            "Every order includes free returns within 30 days so you can test them on the trail.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/shoes/road-racer", response_class=HTMLResponse)
def road_racer() -> HTMLResponse:
    """Road Racer product page with price and no sale or free shipping mention."""
    html = _render_page(
        title="StrideLab Road Racer | $89.99",
        h1="StrideLab Road Racer",
        paragraphs=[
            "The StrideLab Road Racer is our everyday marathon trainer, available for $89.99.",
            "Engineered with breathable mesh and high-rebound foam for tempo runs and race day.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/old-collection", response_class=HTMLResponse)
def old_collection() -> HTMLResponse:
    """Discontinued collection returning HTTP 404."""
    html = _render_page(
        title="404 Not Found | StrideLab",
        h1="Collection Not Found",
        paragraphs=[
            "The previous season collection has been retired and is no longer available.",
            "Visit our home page to browse current StrideLab running shoes.",
        ],
    )
    return HTMLResponse(content=html, status_code=404)


@app.get("/promo")
def promo() -> RedirectResponse:
    """First hop in redirect chain to /promo-2."""
    return RedirectResponse(url="/promo-2", status_code=302)


@app.get("/promo-2")
def promo_2() -> RedirectResponse:
    """Second hop in redirect chain to /sale."""
    return RedirectResponse(url="/sale", status_code=302)


@app.get("/sale", response_class=HTMLResponse)
def sale() -> HTMLResponse:
    """Seasonal sale landing page."""
    html = _render_page(
        title="StrideLab Seasonal Sale | Up to 20% Off",
        h1="StrideLab Seasonal Sale",
        paragraphs=[
            "Save up to 20 percent off selected shoes across our road and trail lineup.",
            "Limited sizes remain for our most popular colorways while supplies last.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/careers", response_class=HTMLResponse)
def careers() -> HTMLResponse:
    """Careers page (used as an excluded URL in guardrails)."""
    html = _render_page(
        title="Careers at StrideLab",
        h1="Join the StrideLab Team",
        paragraphs=[
            "We are hiring footwear designers, biomechanics researchers, and retail specialists.",
            "Work with a passionate team dedicated to helping runners reach their goals.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/finance-offer", response_class=HTMLResponse)
def finance_offer() -> HTMLResponse:
    """Financing offer page missing the required terms-and-conditions disclaimer."""
    html = _render_page(
        title="StrideLab 0% Financing Offer",
        h1="0 Percent Financing on Running Gear",
        paragraphs=[
            "Split your StrideLab purchase into 12 monthly payments with 0 percent financing.",
            "Apply online in minutes and get your new running shoes shipped right away.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/finance-offer-ok", response_class=HTMLResponse)
def finance_offer_ok() -> HTMLResponse:
    """Financing offer page including the required terms-and-conditions disclaimer."""
    html = _render_page(
        title="StrideLab 0% Financing Offer",
        h1="0 Percent Financing on Running Gear",
        paragraphs=[
            "Split your StrideLab purchase into 12 monthly payments with 0 percent financing.",
            "Apply online in minutes and get your new running shoes shipped right away.",
            "Terms and conditions apply.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/soft-404", response_class=HTMLResponse)
def soft_404() -> HTMLResponse:
    """HTTP 200 page whose body indicates the item is not found."""
    html = _render_page(
        title="StrideLab | Product Unavailable",
        h1="Page not found",
        paragraphs=[
            "Page not found and the item is no longer available.",
            "Please check our current catalog for similar running shoes.",
        ],
    )
    return HTMLResponse(content=html, status_code=200)


@app.get("/noindex-page", response_class=HTMLResponse)
def noindex_page() -> HTMLResponse:
    """Page containing a meta robots noindex tag."""
    html = _render_page(
        title="StrideLab Internal Preview",
        h1="Internal Preview Page",
        paragraphs=[
            "This preview page is not intended for search engine indexing.",
            "It is used to verify noindex detection during landing page audits.",
        ],
        extra_head='    <meta name="robots" content="noindex, nofollow" />',
    )
    return HTMLResponse(content=html)


@app.get("/slow", response_class=HTMLResponse)
async def slow_page() -> HTMLResponse:
    """Simulates a slow-loading landing page (4 second delay)."""
    await asyncio.sleep(4)
    html = _render_page(
        title="StrideLab Slow Loading Page",
        h1="Slow Response Page",
        paragraphs=[
            "This page intentionally waits 4 seconds before responding.",
            "It is used to test landing page timeout and latency thresholds.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots_txt() -> PlainTextResponse:
    """Simple robots.txt."""
    return PlainTextResponse("User-agent: *\nDisallow: /careers\n")


@app.get("/sitemap.xml")
def sitemap_xml() -> Response:
    """Simple sitemap.xml."""
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>http://localhost:9000/</loc></url>
  <url><loc>http://localhost:9000/shoes/trail-runner</loc></url>
  <url><loc>http://localhost:9000/shoes/road-racer</loc></url>
  <url><loc>http://localhost:9000/sale</loc></url>
</urlset>
"""
    return Response(content=xml, media_type="application/xml")


# --- LumaPay Mock Routes ---


@app.get("/lumapay/", response_class=HTMLResponse)
def lumapay_home() -> HTMLResponse:
    """LumaPay home page."""
    html = _render_page(
        title="LumaPay | Personal Finance & Banking",
        h1="Simple Banking with LumaPay",
        paragraphs=[
            "LumaPay offers transparent personal loans and high-yield savings accounts.",
            "Manage your finances online with clear terms and no hidden surprises.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/lumapay/personal-loan", response_class=HTMLResponse)
def lumapay_personal_loan() -> HTMLResponse:
    """LumaPay personal loan page with APR range, no hidden fees, and disclaimer."""
    html = _render_page(
        title="LumaPay Personal Loans | 9.5% to 18% APR",
        h1="LumaPay Personal Loans",
        paragraphs=[
            "Borrow what you need with rates from 9.5 to 18 percent APR and no hidden fees.",
            "Check your rate in minutes without impacting your credit score. Terms and conditions apply.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/lumapay/instant-approval", response_class=HTMLResponse)
def lumapay_instant_approval() -> HTMLResponse:
    """LumaPay approval page saying 1 to 2 business days with NO disclaimer."""
    html = _render_page(
        title="LumaPay Loan Approval Timeline",
        h1="Fast Loan Review",
        paragraphs=[
            "Submit your application online and receive a decision—approval takes 1 to 2 business days.",
            "Funds are deposited directly to your linked checking account once verified.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/lumapay/savings", response_class=HTMLResponse)
def lumapay_savings() -> HTMLResponse:
    """LumaPay savings page with 4.1% interest and variable-rate disclaimer."""
    html = _render_page(
        title="LumaPay High-Yield Savings | 4.1% Annual Interest",
        h1="LumaPay Savings Account",
        paragraphs=[
            "Earn 4.1 percent annual interest on your balance with zero monthly maintenance fees.",
            "Rates are variable and subject to change.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/lumapay/old-offer", response_class=HTMLResponse)
def lumapay_old_offer() -> HTMLResponse:
    """Retired LumaPay offer returning HTTP 404."""
    html = _render_page(
        title="404 Offer Expired | LumaPay",
        h1="Offer Not Found",
        paragraphs=[
            "This promotional offer has expired and is no longer available.",
            "Visit LumaPay home to see current personal loan and savings rates.",
        ],
    )
    return HTMLResponse(content=html, status_code=404)


@app.get("/lumapay/promo")
def lumapay_promo() -> RedirectResponse:
    """First hop in LumaPay redirect chain."""
    return RedirectResponse(url="/lumapay/promo-2", status_code=302)


@app.get("/lumapay/promo-2")
def lumapay_promo_2() -> RedirectResponse:
    """Second hop in LumaPay redirect chain."""
    return RedirectResponse(url="/lumapay/personal-loan", status_code=302)


@app.get("/lumapay/careers", response_class=HTMLResponse)
def lumapay_careers() -> HTMLResponse:
    """LumaPay careers page (excluded URL)."""
    html = _render_page(
        title="Careers at LumaPay",
        h1="Join LumaPay",
        paragraphs=[
            "We are hiring engineers, risk analysts, and customer support specialists.",
            "Help us build transparent financial products.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/lumapay/admin-login", response_class=HTMLResponse)
def lumapay_admin_login() -> HTMLResponse:
    """LumaPay internal admin login page (excluded URL)."""
    html = _render_page(
        title="LumaPay Admin Portal",
        h1="Admin Login",
        paragraphs=[
            "Authorized LumaPay staff only.",
            "Please sign in with your corporate credentials.",
        ],
    )
    return HTMLResponse(content=html)


@app.get("/lumapay/soft-404", response_class=HTMLResponse)
def lumapay_soft_404() -> HTMLResponse:
    """LumaPay soft 404 page."""
    html = _render_page(
        title="LumaPay | Page Not Found",
        h1="Page not found",
        paragraphs=[
            "Page not found and the item is no longer available.",
            "Return to the LumaPay home page to explore our products.",
        ],
    )
    return HTMLResponse(content=html, status_code=200)
