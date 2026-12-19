# 3-Minute Demo Script

## Setup (Before Demo)
1. Seed the database: `python scripts/seed_demo.py`
2. Start the backend: `cd backend && uvicorn app.main:app --reload`
3. Start the frontend: `cd frontend && npm run dev`
4. Open `http://localhost:5173`.

## Demo Flow
1. **Dashboard (`/`)**:
   - Point out **StrideLab (`localhost:9000`)** selected in the advertiser dropdown.
   - Show the **Pre vs Post Expansion** card: Pre-expansion scores **92.0 (PASS)** while Post-expansion drops to **63.57 (WARNING)**.
   - Highlight the **Findings by Category** bar chart and **Top 5 Frequent Rules**.
2. **Run Detail (`/runs/:id`)**:
   - Click **View Details** on the latest `post` run.
   - In the **Ads** tab, filter by `critical` severity or sort by score (`Low -> High`).
   - Click a failing ad row (e.g., `Road Racer AI` or `External Domain`) to expand its findings, showing the monospace **evidence** block and **suggested fix**.
   - Switch to the **Search Terms** tab to show competitor/off-intent queries (`nike running shoes`, `free pizza near me`).
   - Switch to the **Pages** tab to show HTTP status codes, redirect counts, and `noindex` flags.
3. **Config (`/config`)**:
   - Navigate to **Config** in the top nav.
   - Add a banned phrase or excluded URL pattern, click **Save New Version**, and show the new version number and version history.
4. **Rules (`/rules`)**:
   - Navigate to **Rules** and search for `GRD-001` to show the rule catalog grouped by category.
