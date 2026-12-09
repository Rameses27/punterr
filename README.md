# Football Predictor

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
