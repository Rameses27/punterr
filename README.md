# Football Predictor

Personal football prediction dashboard (Python + Streamlit), built for use on a PC and hosting on Render.

## What is in this version
- **Worldwide coverage**: top five leagues, European competitions, plus about 30 more leagues from Europe,
  the Americas, Asia, Africa and Australia (ESPN public feed, no key). See the System tab for which leagues
  have data. Add or fix leagues with `EXTRA_ESPN_LEAGUES="CODE=espn.slug|Display Name,..."`.
- **Live games**: scores, minute, goals and cards, auto-refreshing (30 to 120 s). Your picks and slip legs show
  Winning / Losing / Won / Lost. Follow matches to keep them on top.
- **2x / 5x / 10x slips**: built from the best-supported legs, one per match, only when the total odds really
  reach the target. Real bookmaker prices (ESPN/DraftKings, plus The Odds API if you add a key) are used first;
  model fair odds are a labelled fallback. Lock a leg to keep it, swap a leg for the next best.
  Total odds fix the win chance (about 1 in 2, 1 in 5, 1 in 10): no slip is "sure".
- Redesigned dark interface, search and sort, click-a-row match details with every market, Asian handicap,
  accuracy tracker, model check, and a System tab.

## Run on your PC
    pip install -r requirements.txt
    streamlit run app.py
Tick "Demo mode" in the sidebar to try it without any keys.

## Keys (environment variables)
| Name | Needed? | Where |
| --- | --- | --- |
| FOOTBALL_DATA_KEY | recommended | football-data.org (free) |
| DATABASE_URL | recommended on Render | Neon Postgres (free); without it a local SQLite file is used |
| ODDS_API_KEY | optional | the-odds-api.com (more bookmaker prices) |
| HIGHLIGHTLY_KEY | optional | Highlightly |
| APP_PASSWORD | recommended | keeps the hosted site private |
| EXTRA_COMPETITIONS / EXTRA_ESPN_LEAGUES | optional | more leagues |

## Deploy on Render
1. Push the project folder contents to GitHub (never commit `.env`).
2. Render: New, Blueprint, pick the repo (it reads `render.yaml`), then paste your keys.
3. First load syncs history for all leagues and can take a few minutes. Later loads use the database.

## Tests
    pip install pytest
    python -m pytest -q tests
