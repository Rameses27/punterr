"""Optional: best bookmaker prices from The Odds API (free tier ~500 credits/month)."""
import pandas as pd
import requests
import streamlit as st

from config import ODDS_SPORTS
from normalize import similarity


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load_odds(key, comps):
    events, warns = [], []
    for c in comps:
        sport = ODDS_SPORTS.get(c)
        if not sport:
            continue
        try:
            r = requests.get(
                f"https://api.the-odds-api.com/v4/sports/{sport}/odds/",
                timeout=30,
                params=dict(apiKey=key, regions="uk,eu", markets="h2h,totals", oddsFormat="decimal"),
            )
            r.raise_for_status()
        except Exception as e:
            warns.append(f"Odds {c}: {e}")
            continue
        for ev in r.json():
            prices = {}
            for bk in ev.get("bookmakers", []):
                for mk in bk.get("markets", []):
                    for o in mk.get("outcomes", []):
                        if mk["key"] == "h2h":
                            lab = "Draw" if o["name"] == "Draw" else (
                                "Home win" if o["name"] == ev["home_team"] else "Away win"
                            )
                        elif mk["key"] == "totals":
                            lab = f'{o["name"]} {o["point"]:g} goals'
                        else:
                            continue
                        prices[lab] = max(prices.get(lab, 0), o["price"])
            events.append(dict(
                home=ev["home_team"],
                away=ev["away_team"],
                time=pd.Timestamp(ev["commence_time"]),
                prices=prices,
            ))
    return events, warns


def match_prices(events, home_names, away_names, kickoff):
    """Find the odds event for a fixture (names differ between providers)."""
    best, best_s = None, 0.0
    for ev in events:
        if abs(ev["time"] - kickoff) > pd.Timedelta(hours=3):
            continue
        s = similarity(home_names, ev["home"]) + similarity(away_names, ev["away"])
        if s > best_s:
            best, best_s = ev, s
    return best["prices"] if best and best_s >= 1.2 else {}
