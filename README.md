# Football Predictor

Worldwide football prediction dashboard built with **Next.js + Wensity UI** on **Netlify**, backed by **Neon PostgreSQL** and a **Python** Dixon-Coles & Elo model/sync engine running on **GitHub Actions**.

## Architecture
- **Frontend & API (`src/`)**: Next.js App Router + Wensity UI tokens/components deployed on Netlify (`netlify.toml`).
  - Reads precomputed predictions, logged picks, backtests, and coverage from **Neon PostgreSQL** (`@neondatabase/serverless`).
  - Streams live scores, minutes, goals, cards, and pick status (`Winning / Losing / Won / Lost`) directly from ESPN's public scoreboard API via `/api/live`.
  - Interactive **2x / 5x / 10x slips** computed client-side in `src/lib/slips.ts` with instant Lock, Swap, Reset, and Copy.
- **Model & Sync Engine (`sync.py`, `model.py`, `data.py`, `db.py`)**:
  - Scheduled every 2 hours via **GitHub Actions** (`.github/workflows/sync.yml`).
  - Syncs worldwide leagues (Top 5, UEFA, and ~30 World leagues), settles pending predictions, fits the Dixon-Coles + Elo model, writes `daily_predictions` and `backtest_runs` to Neon Postgres.

## Local Development
1. Copy `.env.example` to `.env` (for Python) and `.env.local` (for Next.js) and set `DATABASE_URL` to your Neon connection string.
2. Run the Python sync (or use `--demo` for synthetic data):
   ```bash
   pip install -r requirements.txt
   python sync.py --demo
   ```
3. Run the Next.js app:
   ```bash
   npm install
   npm run dev
   ```

## Environment Variables
| Name | Where | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | GitHub Secrets & Netlify | Neon PostgreSQL connection string |
| `FOOTBALL_DATA_KEY` | GitHub Secrets | football-data.org API key (recommended) |
| `ODDS_API_KEY` | GitHub Secrets | the-odds-api.com key (optional) |
| `HIGHLIGHTLY_KEY` | GitHub Secrets | Highlightly fallback key (optional) |
| `APP_PASSWORD` | Netlify | Optional site password gate |
| `EXTRA_COMPETITIONS` / `EXTRA_ESPN_LEAGUES` | GitHub Variables | Optional extra leagues |

## Tests
```bash
python -m pytest -q tests/test_core.py tests/test_live.py
npm run build
```
