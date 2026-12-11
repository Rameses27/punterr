"""Multi-API fallback data router with circuit-breaker cooldowns and DB caching."""
import time

import pandas as pd
import requests

from concurrent.futures import ThreadPoolExecutor

from config import ALL, ESPN_LEAGUES, FOOTBALL_DATA_COMPS, OTHERS, WORLD
import db
from normalize import canonical_team

COLS = db.COLS
_FD_BASE = "https://api.football-data.org/v4"
_ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
_HL_BASE = "https://soccer.highlightly.net"

_HL_LEAGUE_NAMES = {
    "CL": "UEFA Champions League",
    "EL": "UEFA Europa League",
    "UECL": "UEFA Conference League",
    "PL": "Premier League",
    "PD": "La Liga",
    "SA": "Serie A",
    "BL1": "Bundesliga",
    "FL1": "Ligue 1",
    "DED": "Eredivisie",
    "PPL": "Primeira Liga",
    "ELC": "Championship",
}


def _season_start() -> int:
    now = pd.Timestamp.now(tz="UTC")
    return now.year if now.month >= 7 else now.year - 1


# ----------------------------------------------------------------- Provider 1: football-data.org
def _fd_get(path: str, params: dict, key: str) -> dict:
    for attempt in range(2):
        r = requests.get(_FD_BASE + path, params=params, headers={"
