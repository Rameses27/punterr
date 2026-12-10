# Football Predictor

<<<<<<< HEAD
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
=======
Personal football prediction dashboard (Python + Streamlit).
Covers the top five leagues, Champions League, and a few extra leagues for "other top matches".

## Try it on your PC (demo data, no keys needed)
    pip install -r requirements.txt
    streamlit run app.py

## Use real data
1. Free key: https://www.football-data.org/client/register  -> FOOTBALL_DATA_KEY
2. Optional bookmaker odds and value picks: https://the-odds-api.com -> ODDS_API_KEY
3. Optional password for the hosted site -> APP_PASSWORD

Local (Windows PowerShell):
    $env:FOOTBALL_DATA_KEY="your_key"; streamlit run app.py

## Deploy on Render
1. Put this folder in a GitHub repo (the .env file and keys are never committed).
2. Render dashboard -> New -> Blueprint -> pick the repo (it reads render.yaml).
3. When asked, paste FOOTBALL_DATA_KEY, ODDS_API_KEY (optional) and APP_PASSWORD.
4. Open the URL Render gives you.

Notes
- The free Render plan sleeps after 15 minutes without visitors; the first load after
  sleep takes 1-2 minutes (the free data API allows 10 requests/minute).
  A free uptime pinger (e.g. UptimeRobot, every 5 minutes) keeps it awake.
- Free football-data.org covers the top five leagues and the Champions League.
  Europa League needs a paid plan; then set EXTRA_COMPETITIONS=EL on Render.
- Corners, cards and player markets need a stats source that is not free; planned next.
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
