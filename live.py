"""Live scores, clock, goal/card events and free bookmaker prices from ESPN's public scoreboard.

One request per league covers a whole date range, so the live panel only asks for the
leagues that actually have a match on the chosen day.
"""
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
import streamlit as st

from config import ALL, ESPN_LEAGUES
from normalize import canonical_team

_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
_HEADERS = {"User-Agent": "Mozilla/5.0 (football-predictor personal app)"}
_SLUG_TO_COMP = {slug: comp for comp, slug in ESPN_LEAGUES.items()}


# ----------------------------------------------------------------- prices
def american_to_decimal(value) -> float | None:
    """'+160' -> 2.60, '-135' -> 1.74, 'EVEN' -> 2.00. Returns None if unreadable."""
    if value is None:
        return None
    s = str(value).strip().upper().replace("EVEN", "+100")
    try:
        n = float(s)
    except ValueError:
        return None
    if n == 0:
        return None
    return round(1 + n / 100, 2) if n > 0 else round(1 + 100 / abs(n), 2)


def _line(value) -> float | None:
    try:
        return float(str(value).lower().lstrip("ou+ ").strip() or "nan") if value is not None else None
    except ValueError:
        return None


def _signed_line(value) -> float | None:
    try:
        return float(str(value).strip()) if value not in (None, "") else None
    except ValueError:
        return None


def _block(blk: dict) -> dict:
    """ESPN keeps 'open' and 'close' prices; use the latest one that exists."""
    blk = blk or {}
    return blk.get("close") or blk.get("open") or {}


def extract_prices(competition: dict) -> dict[str, float]:
    """Map ESPN's (DraftKings) odds block onto this app's market labels."""
    odds_list = competition.get("odds") or []
    if not odds_list or not isinstance(odds_list[0], dict):
        return {}
    odds = odds_list[0]
    out: dict[str, float] = {}

    ml = odds.get("moneyline") or {}
    for side, label in (("home", "Home win"), ("draw", "Draw"), ("away", "Away win")):
        price = american_to_decimal(_block(ml.get(side)).get("odds"))
        if price:
            out[label] = price

    total = odds.get("total") or {}
    for side, word in (("over", "Over"), ("under", "Under")):
        blk = _block(total.get(side))
        line, price = _line(blk.get("line")), american_to_decimal(blk.get("odds"))
        if line is not None and price:
            out[f"{word} {line:g} goals"] = price

    spread = odds.get("pointSpread") or {}
    for side, word in (("home", "Home"), ("away", "Away")):
        blk = _block(spread.get(side))
        line, price = _signed_line(blk.get("line")), american_to_decimal(blk.get("odds"))
        if line is not None and price and abs(line) in (1.5, 2.5):
            out[f"{word} {line:+g}"] = price
    return out


# ----------------------------------------------------------------- events & status
def _state(status: dict) -> tuple[str, str]:
    """Return (our status, short label for the minute column)."""
    t = (status or {}).get("type") or {}
    name, state = str(t.get("name", "")).upper(), str(t.get("state", "")).lower()
    if state == "post" or "FULL_TIME" in name or "FINAL" in name:
        return "FINISHED", "FT"
    if "POSTPONED" in name:
        return "POSTPONED", "PP"
    if "CANCEL" in name:
        return "CANCELLED", "CAN"
    if "HALFTIME" in name:
        return "IN_PLAY", "HT"
    if state == "in":
        clock = str((status or {}).get("displayClock") or "").strip()
        return "IN_PLAY", clock or "LIVE"
    return "TIMED", ""


def _events(details: list, home_id: str) -> list[dict]:
    out = []
    for d in details or []:
        if not isinstance(d, dict):
            continue
        type_text = str(((d.get("type") or {}) if isinstance(d.get("type"), dict) else {}).get("text", "")).lower()
        if d.get("scoringPlay") or "goal" in type_text:
            kind = "goal"
        elif d.get("redCard") or "red card" in type_text:
            kind = "red"
        elif d.get("yellowCard") or "yellow" in type_text:
            kind = "yellow"
        else:
            continue
        who_list = d.get("athletesInvolved") or []
        who = who_list[0] if who_list and isinstance(who_list[0], dict) else {}
        team_obj = d.get("team") if isinstance(d.get("team"), dict) else {}
        clock_obj = d.get("clock") if isinstance(d.get("clock"), dict) else {}
        out.append({
            "kind": kind,
            "minute": str(clock_obj.get("displayValue") or ""),
            "player": who.get("shortName") or who.get("displayName") or "",
            "side": "home" if str(team_obj.get("id")) == str(home_id) else "away",
            "note": "own goal" if d.get("ownGoal") else ("penalty" if d.get("penaltyKick") else ""),
        })
    return out


def _score(v) -> int | None:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def parse_scoreboard(js: dict, comp: str) -> list[dict]:
    rows = []
    if not isinstance(js, dict):
        return rows
    evs = js.get("events")
    if not isinstance(evs, list):
        return rows
    for ev in evs:
        if not isinstance(ev, dict):
            continue
        comps = ev.get("competitions") or []
        if not comps or not isinstance(comps[0], dict):
            continue
        c = comps[0]
        cps = [x for x in (c.get("competitors") or []) if isinstance(x, dict)]
        hc = next((x for x in cps if x.get("homeAway") == "home"), None)
        ac = next((x for x in cps if x.get("homeAway") == "away"), None)
        if not hc or not ac:
            continue
        ht = hc.get("team") if isinstance(hc.get("team"), dict) else {}
        at = ac.get("team") if isinstance(ac.get("team"), dict) else {}
        h = ht.get("shortDisplayName") or ht.get("displayName") or ht.get("name")
        a = at.get("shortDisplayName") or at.get("displayName") or at.get("name")
        if not h or not a:
            continue
        status_obj = c.get("status") if isinstance(c.get("status"), dict) else (
            ev.get("status") if isinstance(ev.get("status"), dict) else {}
        )
        status, minute = _state(status_obj)
        venue = c.get("venue") if isinstance(c.get("venue"), dict) else {}
        addr = venue.get("address") if isinstance(venue.get("address"), dict) else {}
        links = [l for l in (ev.get("links") or []) if isinstance(l, dict)]
        rows.append({
            "id": f"espn-{ev.get('id')}",
            "comp": comp,
            "league": ALL.get(comp, comp),
            "date": pd.Timestamp(ev.get("date")),
            "status": status,
            "minute": minute,
            "home": canonical_team(h),
            "away": canonical_team(a),
            "hg": _score(hc.get("score")) if status != "TIMED" else None,
            "ag": _score(ac.get("score")) if status != "TIMED" else None,
            "venue": venue.get("fullName") or "",
            "venue_country": addr.get("country") or "",
            "events": _events(c.get("details"), ht.get("id")),
            "prices": extract_prices(c),
            "link": next((l.get("href") for l in links if "summary" in (l.get("rel") or [])), ""),
        })
    return rows


# ----------------------------------------------------------------- fetching
def _get_scoreboard(slug: str, params: dict) -> list[dict]:
    r = requests.get(f"{_BASE}/{slug}/scoreboard", headers=_HEADERS, timeout=20, params=params)
    r.raise_for_status()
    data = r.json()
    if not isinstance(data, dict):
        return []
    evs = data.get("events")
    if not isinstance(evs, list):
        return []
    return [ev for ev in evs if isinstance(ev, dict)]


def _fetch_one(comp: str, d0: str, d1: str) -> tuple[str, list[dict], str | None]:
    slug = ESPN_LEAGUES.get(comp)
    if not slug:
        return comp, [], None
    try:
        try:
            events = _get_scoreboard(slug, {"dates": f"{d0}-{d1}", "limit": 300})
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else 0
            if code != 400:
                raise
            events = []
            for day_str in pd.date_range(
                pd.to_datetime(d0).strftime("%Y-%m-%d"),
                pd.to_datetime(d1).strftime("%Y-%m-%d"),
            ).strftime("%Y%m%d"):
                try:
                    events.extend(_get_scoreboard(slug, {"dates": day_str, "limit": 300}))
                except requests.HTTPError:
                    continue
            if not events:
                events = _get_scoreboard(slug, {"limit": 300})

        seen_ids = set()
        deduped = []
        for ev in events:
            eid = ev.get("id")
            if eid and eid in seen_ids:
                continue
            if eid:
                seen_ids.add(eid)
            deduped.append(ev)

        return comp, parse_scoreboard({"events": deduped}, comp), None
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else 0
        return comp, [], f"{ALL.get(comp, comp)}: HTTP {code}"
    except Exception as e:
        return comp, [], f"{ALL.get(comp, comp)}: {str(e)[:60]}"


def fetch_board(comps: tuple[str, ...], d0: str, d1: str, workers: int = 8) -> tuple[list[dict], list[str]]:
    """Fetch scoreboards for several leagues in parallel. Never raises."""
    rows, notes = [], []
    if not comps:
        return rows, notes
    with ThreadPoolExecutor(max_workers=min(workers, len(comps))) as ex:
        for _, part, err in ex.map(lambda c: _fetch_one(c, d0, d1), comps):
            rows.extend(part)
            if err:
                notes.append(err)
    return rows, notes


@st.cache_data(ttl=30, show_spinner=False)
def load_board(comps: tuple[str, ...], d0: str, d1: str):
    """Cached for 30 seconds so several panels (and reruns) share one request round."""
    return fetch_board(comps, d0, d1)


def window(day) -> tuple[str, str]:
    """ESPN buckets dates by its own clock, so ask for the day before and after too."""
    d = pd.Timestamp(day)
    return (d - pd.Timedelta(days=1)).strftime("%Y%m%d"), (d + pd.Timedelta(days=1)).strftime("%Y%m%d")


# ----------------------------------------------------------------- pick tracking
def pick_state(label: str, hg: int | None, ag: int | None, status: str) -> str:
    """How a pick stands right now: 'won' / 'lost' once finished, 'winning' / 'losing' while live."""
    from model import settle_market

    if hg is None or ag is None or status == "TIMED":
        return "pending"
    res = settle_market(label, hg, ag)
    if status == "FINISHED":
        return res
    return {"won": "winning", "half_win": "winning", "push": "level",
            "half_loss": "losing", "lost": "losing"}.get(res, "pending")
