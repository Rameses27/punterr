import os

TZ = "Africa/Lagos"

# Core competitions (football-data.org codes)
TOP5 = {
    "PL": "Premier League",
    "PD": "La Liga",
    "SA": "Serie A",
    "BL1": "Bundesliga",
    "FL1": "Ligue 1",
}

# European competitions (CL via football-data.org + ESPN; EL & UECL via ESPN/Highlightly)
EUROPE = {
    "CL": "Champions League",
    "EL": "Europa League",
    "UECL": "Conference League",
}

# Extra competitions via env var if needed
for _code in filter(None, os.environ.get("EXTRA_COMPETITIONS", "").replace(" ", "").split(",")):
    if _code not in EUROPE and _code not in TOP5:
        EUROPE[_code] = _code

# Pool used for "other top matches of the day"
OTHERS = {
    "DED": "Eredivisie",
    "PPL": "Primeira Liga",
    "ELC": "Championship",
}

ALL = {**EUROPE, **TOP5, **OTHERS}

# Competitions supported by football-data.org free tier
FOOTBALL_DATA_COMPS = {"CL", "PL", "PD", "SA", "BL1", "FL1", "DED", "PPL", "ELC"}

# ESPN public JSON slugs (no API key required)
ESPN_LEAGUES = {
    "CL": "uefa.champions",
    "EL": "uefa.europa",
    "UECL": "uefa.europa.conf",
    "PL": "eng.1",
    "PD": "esp.1",
    "SA": "ita.1",
    "BL1": "ger.1",
    "FL1": "fra.1",
    "DED": "ned.1",
    "PPL": "por.1",
    "ELC": "eng.2",
}

# The Odds API sport keys (optional, for bookmaker odds and value picks)
ODDS_SPORTS = {
    "PL": "soccer_epl",
    "PD": "soccer_spain_la_liga",
    "SA": "soccer_italy_serie_a",
    "BL1": "soccer_germany_bundesliga",
    "FL1": "soccer_france_ligue_one",
    "CL": "soccer_uefa_champs_league",
    "EL": "soccer_uefa_europa_league",
    "UECL": "soccer_uefa_europa_conference_league",
    "DED": "soccer_netherlands_eredivisie",
    "PPL": "soccer_portugal_primeira_liga",
    "ELC": "soccer_efl_champ",
}
