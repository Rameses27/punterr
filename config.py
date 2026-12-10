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

<<<<<<< HEAD

# ---------------------------------------------------------------- worldwide (ESPN only, no key)
# code -> (display name, ESPN slug). Slugs that ESPN does not serve are skipped
# automatically and shown on the System tab. Add more with the env var
#   EXTRA_ESPN_LEAGUES="code=slug|Name,code2=slug2|Name2"
WORLD = {
    "SCO": ("Scottish Premiership", "sco.1"),
    "BEL": ("Belgian Pro League", "bel.1"),
    "TUR": ("Turkish Super Lig", "tur.1"),
    "GRE": ("Greek Super League", "gre.1"),
    "AUT": ("Austrian Bundesliga", "aut.1"),
    "SUI": ("Swiss Super League", "sui.1"),
    "DEN": ("Danish Superliga", "den.1"),
    "SWE": ("Allsvenskan", "swe.1"),
    "NOR": ("Eliteserien", "nor.1"),
    "RUS": ("Russian Premier League", "rus.1"),
    "ENG3": ("English League One", "eng.3"),
    "ESP2": ("Spanish Segunda", "esp.2"),
    "ITA2": ("Italian Serie B", "ita.2"),
    "GER2": ("German 2. Bundesliga", "ger.2"),
    "FRA2": ("French Ligue 2", "fra.2"),
    "USA": ("MLS", "usa.1"),
    "MEX": ("Liga MX", "mex.1"),
    "BRA": ("Brazilian Serie A", "bra.1"),
    "ARG": ("Argentine Primera", "arg.1"),
    "COL": ("Colombian Primera A", "col.1"),
    "CHI": ("Chilean Primera", "chi.1"),
    "JPN": ("J1 League", "jpn.1"),
    "KOR": ("K League 1", "kor.1"),
    "CHN": ("Chinese Super League", "chn.1"),
    "AUS": ("A-League Men", "aus.1"),
    "KSA": ("Saudi Pro League", "ksa.1"),
    "RSA": ("South African PSL", "rsa.1"),
    "LIB": ("Copa Libertadores", "conmebol.libertadores"),
    "SUD": ("Copa Sudamericana", "conmebol.sudamericana"),
    "CAFCL": ("CAF Champions League", "caf.champions"),
}
for _item in filter(None, os.environ.get("EXTRA_ESPN_LEAGUES", "").split(",")):
    try:
        _code, _rest = _item.split("=", 1)
        _slug, _name = (_rest.split("|", 1) + [_rest])[:2]
        WORLD[_code.strip().upper()] = (_name.strip(), _slug.strip())
    except ValueError:
        pass

WORLD_NAMES = {c: v[0] for c, v in WORLD.items()}

ALL = {**EUROPE, **TOP5, **OTHERS, **WORLD_NAMES}
=======
ALL = {**EUROPE, **TOP5, **OTHERS}
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7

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

<<<<<<< HEAD
ESPN_LEAGUES.update({c: v[1] for c, v in WORLD.items()})

=======
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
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
