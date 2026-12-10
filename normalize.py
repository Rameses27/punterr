"""Canonical team-name normalization across football-data.org, ESPN, and The Odds API."""
import re
import unicodedata
from difflib import SequenceMatcher

_DROP = {
    "fc", "afc", "cf", "sc", "ssc", "sv", "fk", "cd", "ud", "rc", "ac", "as",
    "sk", "vfb", "fsv", "tsg", "rcd", "sd", "ca", "og", "us", "ss", "calcio",
    "de", "del", "la", "le", "les", "the", "and",
}

# Normalized token string -> canonical display name
_ALIASES = {
    "manchester united": "Man United",
    "man united": "Man United",
    "man utd": "Man United",
    "manchester city": "Man City",
    "man city": "Man City",
    "tottenham hotspur": "Tottenham",
    "tottenham": "Tottenham",
    "spurs": "Tottenham",
    "wolverhampton wanderers": "Wolves",
    "wolverhampton": "Wolves",
    "wolves": "Wolves",
    "brighton hove albion": "Brighton",
    "brighton and hove albion": "Brighton",
    "brighton": "Brighton",
    "newcastle united": "Newcastle",
    "newcastle": "Newcastle",
    "west ham united": "West Ham",
    "west ham": "West Ham",
    "nottingham forest": "Nottingham Forest",
    "nottm forest": "Nottingham Forest",
    "crystal palace": "Crystal Palace",
    "aston villa": "Aston Villa",
    "leicester city": "Leicester",
    "leicester": "Leicester",
    "ipswich town": "Ipswich",
    "ipswich": "Ipswich",
    "bournemouth": "Bournemouth",
    "paris saint germain": "PSG",
    "paris sg": "PSG",
    "psg": "PSG",
    "bayern munchen": "Bayern Munich",
    "bayern munich": "Bayern Munich",
    "bayern": "Bayern Munich",
    "borussia dortmund": "Dortmund",
    "dortmund": "Dortmund",
    "bayer 04 leverkusen": "Leverkusen",
    "bayer leverkusen": "Leverkusen",
    "leverkusen": "Leverkusen",
    "rb leipzig": "RB Leipzig",
    "leipzig": "RB Leipzig",
    "eintracht frankfurt": "Frankfurt",
    "internazionale": "Inter Milan",
    "internazionale milano": "Inter Milan",
    "inter milan": "Inter Milan",
    "inter": "Inter Milan",
    "milan": "AC Milan",
    "ac milan": "AC Milan",
    "juventus": "Juventus",
    "napoli": "Napoli",
    "roma": "AS Roma",
    "lazio": "Lazio",
    "atalanta": "Atalanta",
    "atletico madrid": "Atletico Madrid",
    "atletico": "Atletico Madrid",
    "real madrid": "Real Madrid",
    "barcelona": "Barcelona",
    "athletic club": "Athletic Bilbao",
    "athletic bilbao": "Athletic Bilbao",
    "real sociedad": "Real Sociedad",
    "real betis": "Real Betis",
    "sporting cp": "Sporting CP",
    "sporting lisbon": "Sporting CP",
    "sporting clube portugal": "Sporting CP",
    "benfica": "Benfica",
    "sl benfica": "Benfica",
    "porto": "Porto",
    "ajax": "Ajax",
    "psv eindhoven": "PSV",
    "psv": "PSV",
    "feyenoord": "Feyenoord",
}


def norm_tokens(name: str) -> str:
    """Strip accents, punctuation, and common club prefixes/suffixes."""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    tokens = [t for t in re.sub(r"[^a-z0-9 ]", " ", s).split() if t not in _DROP]
    return " ".join(tokens)


def canonical_team(name: str, extra_aliases: dict[str, str] | None = None) -> str:
    """Map provider-specific team names to a single canonical display name."""
    raw = str(name or "").strip()
    if not raw:
        return raw
    key = norm_tokens(raw)
    if extra_aliases and key in extra_aliases:
        return extra_aliases[key]
    if key in _ALIASES:
        return _ALIASES[key]
    return raw


def team_slug(name: str) -> str:
    """Stable lowercase slug for building provider-neutral match UIDs."""
    return norm_tokens(canonical_team(name)).replace(" ", "-")


def similarity(names: tuple[str, ...] | list[str], other: str) -> float:
    """Fuzzy similarity between a set of candidate team names and a target name."""
    best = 0.0
    o = norm_tokens(canonical_team(other))
    for n in names:
        nt = norm_tokens(canonical_team(n))
        if not nt or not o:
            continue
        if len(nt) >= 3 and (nt in o or o in nt):
            return 1.0
        best = max(best, SequenceMatcher(None, nt, o).ratio())
    return best
