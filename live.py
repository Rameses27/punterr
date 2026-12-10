"""Live scores, clock, goal/card events and free bookmaker prices from ESPN,
with optional secondary live-game partners: API-Football, FotMob, and Sofascore.

All providers normalize to the same row schema and merge by (comp, home, away),
preferring whichever source has active live status, clock/minute, or scores.
"""
from concurrent.futures import ThreadPoolExecutor
import os

import pandas as pd
import requests
import streamlit as st

from config import ALL, ESPN_LEAGUES
from normalize import canonical_team

_ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
_APIFOOTBALL_BASE = "https://v3.football.api-sports.io"
_FOTMOB_MATCHES_URL = "https://www.fotmob.com/api/matches"
_SOFASCORE_LIVE_URL = "https://api.sofascore.com/api/v1/sport/football/events/live"

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
}


# Optional league ID mappings for secondary providers (override via env if needed)
APIFOOTBALL_LEAGUES: dict[str, int] = {
    "ENG.1": 39,
    "ESP.1": 140,
    "ITA.1": 135,
    "GER.1": 78,
    "FRA.1": 61,
    "UEFA.CHAMPIONS": 2,
    "UEFA.EUROPA": 3,
    "UEFA.EUROPA.CONF": 848,
    "NED.1": 88,
    "POR.1": 94,
    "BEL.1": 144,
    "SCO.1": 179,
    "TUR.1": 203,
    "GRE.1": 197,
    "SUI.1": 207,
    "AUT.1": 218,
    "DEN.1": 119,
    "NOR.1": 103,
    "SWE.1": 113,
    "POL.1": 106,
    "CZE.1": 345,
    "CRO.1": 210,
    "UKR.1": 333,
    "USA.1": 253,
    "MEX.1": 262,
    "BRA.1": 71,
    "ARG.1": 128,
    "JPN.1": 98,
    "KOR.1": 292,
    "SAU.1": 307,
    "AUS.1": 188,
    "EGY.1": 233,
    "RSA.1": 288,
}

# FotMob competition IDs / league slugs commonly used on fotmob.com
FOTMOB_LEAGUES: dict[str, int] = {
    "ENG.1": 47,
    "ESP.1": 87,
    "ITA.1": 55,
    "GER.1": 54,
    "FRA.1": 53,
    "UEFA.CHAMPIONS": 42,
    "UEFA.EUROPA": 73,
    "UEFA.EUROPA.CONF": 10216,
    "NED.1": 57,
    "POR.1": 61,
    "BEL.1": 40,
    "SCO.1": 64,
    "TUR.1": 71,
    "USA.1": 130,
    "BRA.1": 268,
    "ARG.1": 112,
    "SAU.1": 9108,
}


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
        type_obj = d.get("type") if isinstance(d.get("type"), dict) else {}
        type_text = str(type_obj.get("text", "")).lower()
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


def _empty_row(
    row_id: str,
    comp: str,
    dt,
    status: str,
    minute: str,
    home: str,
    away: str,
    hg: int | None = None,
    ag: int | None = None,
    venue: str = "",
    venue_country: str = "",
    events: list[dict] | None = None,
    prices: dict[str, float] | None = None,
    link: str = "",
) -> dict:
    return {
        "id": row_id,
        "comp": comp,
        "league": ALL.get(comp, comp),
        "date": pd.Timestamp(dt),
        "status": status,
        "minute": minute,
        "home": canonical_team(home),
        "away": canonical_team(away),
        "hg": hg if status != "TIMED" else None,
        "ag": ag if status != "TIMED" else None,
        "venue": venue,
        "venue_country": venue_country,
        "events": events or [],
        "prices": prices or {},
        "link": link,
    }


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
        rows.append(_empty_row(
            row_id=f"espn-{ev.get('id')}",
            comp=comp,
            dt=ev.get("date"),
            status=status,
            minute=minute,
            home=h,
            away=a,
            hg=_score(hc.get("score")),
            ag=_score(ac.get("score")),
            venue=venue.get("fullName") or "",
            venue_country=addr.get("country") or "",
            events=_events(c.get("details"), ht.get("id")),
            prices=extract_prices(c),
            link=next((l.get("href") for l in links if "summary" in (l.get("rel") or [])), ""),
        ))
    return rows


# ----------------------------------------------------------------- ESPN fetching
def _get_scoreboard(slug: str, params: dict) -> list[dict]:
    r = requests.get(f"{_ESPN_BASE}/{slug}/scoreboard", headers=_HEADERS, timeout=20, params=params)
    r.raise_for_status()
    data = r.json()
    if not isinstance(data, dict):
        return []
    evs = data.get("events")
    if not isinstance(evs, list):
        return []
    return [ev for ev in evs if isinstance(ev, dict)]


def _fetch_espn_one(comp: str, d0: str, d1: str) -> tuple[str, list[dict], str | None]:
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


# ----------------------------------------------------------------- API-Football partner
def _map_apifootball_status(short_code: str, elapsed) -> tuple[str, str]:
    sc = str(short_code or "").upper()
    if sc in ("FT", "AET", "PEN"):
        return "FINISHED", sc
    if sc in ("PST",):
        return "POSTPONED", "PP"
    if sc in ("CANC", "ABD", "AWD", "WO"):
        return "CANCELLED", "CAN"
    if sc == "HT":
        return "IN_PLAY", "HT"
    if sc in ("1H", "2H", "ET", "P", "LIVE", "BT"):
        mins = f"{elapsed}'" if elapsed not in (None, "") else "LIVE"
        return "IN_PLAY", mins
    return "TIMED", ""


def _fetch_apifootball(comps: tuple[str, ...], d0: str, d1: str) -> tuple[list[dict], list[str]]:
    key = os.environ.get("API_FOOTBALL_KEY", "").strip()
    if not key:
        return [], []
    rev_leagues = {v: k for k, v in APIFOOTBALL_LEAGUES.items() if k in comps}
    if not rev_leagues:
        return [], []

    headers = {"x-apisports-key": key}
    rows, notes = [], []
    dates = list(pd.date_range(pd.to_datetime(d0).strftime("%Y-%m-%d"), pd.to_datetime(d1).strftime("%Y-%m-%d")).strftime("%Y-%m-%d"))
    for dt_str in dates[:3]:
        try:
            r = requests.get(f"{_APIFOOTBALL_BASE}/fixtures", headers=headers, timeout=15, params={"date": dt_str})
            r.raise_for_status()
            payload = r.json()
            if not isinstance(payload, dict):
                continue
            errs = payload.get("errors")
            if errs:
                notes.append(f"API-Football: {str(errs)[:60]}")
                break
            for item in payload.get("response") or []:
                if not isinstance(item, dict):
                    continue
                lg = item.get("league") if isinstance(item.get("league"), dict) else {}
                comp = rev_leagues.get(lg.get("id"))
                if not comp:
                    continue
                fix = item.get("fixture") if isinstance(item.get("fixture"), dict) else {}
                st_obj = fix.get("status") if isinstance(fix.get("status"), dict) else {}
                teams = item.get("teams") if isinstance(item.get("teams"), dict) else {}
                home_t = teams.get("home") if isinstance(teams.get("home"), dict) else {}
                away_t = teams.get("away") if isinstance(teams.get("away"), dict) else {}
                goals = item.get("goals") if isinstance(item.get("goals"), dict) else {}
                h_name = home_t.get("name")
                a_name = away_t.get("name")
                if not h_name or not a_name:
                    continue
                status, minute = _map_apifootball_status(st_obj.get("short"), st_obj.get("elapsed"))
                venue_obj = fix.get("venue") if isinstance(fix.get("venue"), dict) else {}
                rows.append(_empty_row(
                    row_id=f"apifb-{fix.get('id')}",
                    comp=comp,
                    dt=fix.get("date"),
                    status=status,
                    minute=minute,
                    home=h_name,
                    away=a_name,
                    hg=_score(goals.get("home")),
                    ag=_score(goals.get("away")),
                    venue=venue_obj.get("name") or "",
                    venue_country=venue_obj.get("city") or "",
                ))
        except Exception as e:
            notes.append(f"API-Football: {str(e)[:60]}")
            break
    return rows, notes


# ----------------------------------------------------------------- FotMob partner
def _fetch_fotmob(comps: tuple[str, ...], d0: str) -> tuple[list[dict], list[str]]:
    if os.environ.get("ENABLE_FOTMOB", "1").strip() == "0":
        return [], []
    rev_leagues = {v: k for k, v in FOTMOB_LEAGUES.items() if k in comps}
    if not rev_leagues:
        return [], []
    try:
        date_compact = pd.to_datetime(d0).strftime("%Y%m%d")
        r = requests.get(_FOTMOB_MATCHES_URL, headers=_HEADERS, timeout=12, params={"date": date_compact})
        if r.status_code != 200:
            return [], [f"FotMob: HTTP {r.status_code}"]
        data = r.json()
        if not isinstance(data, dict):
            return [], []
        rows = []
        for lg_block in data.get("leagues") or []:
            if not isinstance(lg_block, dict):
                continue
            comp = rev_leagues.get(lg_block.get("primaryId") or lg_block.get("id"))
            if not comp:
                continue
            for m in lg_block.get("matches") or []:
                if not isinstance(m, dict):
                    continue
                home_obj = m.get("home") if isinstance(m.get("home"), dict) else {}
                away_obj = m.get("away") if isinstance(m.get("away"), dict) else {}
                h_name = home_obj.get("shortName") or home_obj.get("name")
                a_name = away_obj.get("shortName") or away_obj.get("name")
                if not h_name or not a_name:
                    continue
                st_obj = m.get("status") if isinstance(m.get("status"), dict) else {}
                started = bool(st_obj.get("started"))
                finished = bool(st_obj.get("finished"))
                cancelled = bool(st_obj.get("cancelled"))
                if cancelled:
                    status, minute = "CANCELLED", "CAN"
                elif finished:
                    status, minute = "FINISHED", "FT"
                elif started:
                    live_time = st_obj.get("liveTime") if isinstance(st_obj.get("liveTime"), dict) else {}
                    minute = str(live_time.get("short") or live_time.get("long") or "LIVE")
                    status = "IN_PLAY"
                else:
                    status, minute = "TIMED", ""
                score_str = str(st_obj.get("scoreStr") or "")
                hg = ag = None
                if "-" in score_str and status != "TIMED":
                    parts = [p.strip() for p in score_str.split("-", 1)]
                    hg, ag = _score(parts[0]), _score(parts[1])
                rows.append(_empty_row(
                    row_id=f"fotmob-{m.get('id')}",
                    comp=comp,
                    dt=st_obj.get("utcTime") or pd.to_datetime(d0),
                    status=status,
                    minute=minute,
                    home=h_name,
                    away=a_name,
                    hg=hg,
                    ag=ag,
                ))
        return rows, []
    except Exception as e:
        return [], [f"FotMob: {str(e)[:60]}"]


# ----------------------------------------------------------------- Sofascore partner
def _fetch_sofascore_live(comps: tuple[str, ...]) -> tuple[list[dict], list[str]]:
    if os.environ.get("ENABLE_SOFASCORE", "1").strip() == "0":
        return [], []
    try:
        r = requests.get(_SOFASCORE_LIVE_URL, headers=_HEADERS, timeout=12)
        if r.status_code != 200:
            return [], [f"Sofascore: HTTP {r.status_code}"]
        data = r.json()
        if not isinstance(data, dict):
            return [], []
        rows = []
        for ev in data.get("events") or []:
            if not isinstance(ev, dict):
                continue
            tournament = ev.get("tournament") if isinstance(ev.get("tournament"), dict) else {}
            unique_t = tournament.get("uniqueTournament") if isinstance(tournament.get("uniqueTournament"), dict) else {}
            t_name = str(unique_t.get("name") or tournament.get("name") or "").lower()
            matched_comp = next(
                (c for c in comps if ALL.get(c, "").lower() and ALL[c].lower() in t_name),
                None,
            )
            if not matched_comp:
                continue
            home_obj = ev.get("homeTeam") if isinstance(ev.get("homeTeam"), dict) else {}
            away_obj = ev.get("awayTeam") if isinstance(ev.get("awayTeam"), dict) else {}
            h_name = home_obj.get("shortName") or home_obj.get("name")
            a_name = away_obj.get("shortName") or away_obj.get("name")
            if not h_name or not a_name:
                continue
            st_obj = ev.get("status") if isinstance(ev.get("status"), dict) else {}
            st_type = str(st_obj.get("type") or "").lower()
            if st_type == "finished":
                status, minute = "FINISHED", "FT"
            elif st_type == "inprogress":
                status, minute = "IN_PLAY", str(st_obj.get("description") or "LIVE")
            elif st_type == "canceled":
                status, minute = "CANCELLED", "CAN"
            elif st_type == "postponed":
                status, minute = "POSTPONED", "PP"
            else:
                status, minute = "TIMED", ""
            hs = ev.get("homeScore") if isinstance(ev.get("homeScore"), dict) else {}
            as_ = ev.get("awayScore") if isinstance(ev.get("awayScore"), dict) else {}
            ts = ev.get("startTimestamp")
            dt = pd.to_datetime(ts, unit="s", utc=True) if ts else pd.Timestamp.now(tz="UTC")
            rows.append(_empty_row(
                row_id=f"sofa-{ev.get('id')}",
                comp=matched_comp,
                dt=dt,
                status=status,
                minute=minute,
                home=h_name,
                away=a_name,
                hg=_score(hs.get("current")),
                ag=_score(as_.get("current")),
            ))
        return rows, []
    except Exception as e:
        return [], [f"Sofascore: {str(e)[:60]}"]


# ----------------------------------------------------------------- merge & board
def _richness_score(row: dict) -> tuple[int, int, int, int]:
    is_live = 1 if row.get("status") == "IN_PLAY" else 0
    has_scores = 1 if (row.get("hg") is not None and row.get("ag") is not None) else 0
    has_minute = 1 if str(row.get("minute") or "").strip() else 0
    has_events = 1 if row.get("events") else 0
    return (is_live, has_scores, has_minute, has_events)


def _merge_rows(primary_rows: list[dict], extra_rows: list[dict]) -> list[dict]:
    merged: dict[tuple, dict] = {}
    for r in primary_rows:
        key = (r["comp"], r["home"], r["away"])
        merged[key] = dict(r)
    for r in extra_rows:
        key = (r["comp"], r["home"], r["away"])
        cur = merged.get(key)
        if cur is None:
            merged[key] = dict(r)
            continue
        if _richness_score(r) > _richness_score(cur):
            kept_prices = cur.get("prices") or {}
            kept_link = cur.get("link") or ""
            updated = dict(r)
            if not updated.get("prices") and kept_prices:
                updated["prices"] = kept_prices
            if not updated.get("link") and kept_link:
                updated["link"] = kept_link
            merged[key] = updated
        else:
            if not cur.get("events") and r.get("events"):
                cur["events"] = r["events"]
            if not cur.get("prices") and r.get("prices"):
                cur["prices"] = r["prices"]
    return list(merged.values())


def fetch_board(comps: tuple[str, ...], d0: str, d1: str, workers: int = 8) -> tuple[list[dict], list[str]]:
    """Fetch scoreboards from ESPN plus API-Football, FotMob, and Sofascore in parallel. Never raises."""
    rows, notes = [], []
    if not comps:
        return rows, notes

    with ThreadPoolExecutor(max_workers=min(workers, max(1, len(comps)))) as ex:
        for _, part, err in ex.map(lambda c: _fetch_espn_one(c, d0, d1), comps):
            rows.extend(part)
            if err:
                notes.append(err)

    extra_rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=3) as partner_ex:
        fut_api = partner_ex.submit(_fetch_apifootball, comps, d0, d1)
        fut_fm = partner_ex.submit(_fetch_fotmob, comps, d0)
        fut_sofa = partner_ex.submit(_fetch_sofascore_live, comps)

        for fut in (fut_api, fut_fm, fut_sofa):
            try:
                p_rows, p_notes = fut.result()
                extra_rows.extend(p_rows)
                notes.extend(p_notes)
            except Exception as e:
                notes.append(f"Partner error: {str(e)[:60]}")

    return _merge_rows(rows, extra_rows), notes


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
