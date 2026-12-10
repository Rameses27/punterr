"""Persistent storage: Neon PostgreSQL in production, local SQLite fallback on PC."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3

import pandas as pd

from model import settle_market
from normalize import canonical_team, team_slug

COLS = ["id", "comp", "date", "status", "home", "away", "home_full", "away_full", "hg", "ag"]
_LOCAL_DB = Path(__file__).parent / "data" / "predictor.db"


def _pg_url() -> str:
    return os.environ.get("DATABASE_URL", "").strip()


def using_postgres() -> bool:
    return bool(_pg_url())


def db_backend_label() -> str:
    return "Neon PostgreSQL" if using_postgres() else f"Local SQLite ({_LOCAL_DB.name})"


@contextmanager
def _conn():
    url = _pg_url()
    if url:
        import psycopg
        with psycopg.connect(url) as conn:
            yield conn, "%s"
    else:
        _LOCAL_DB.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(_LOCAL_DB, timeout=15)
        try:
            yield conn, "?"
            conn.commit()
        finally:
            conn.close()


def init_db() -> None:
    """Create tables if they do not exist."""
    with _conn() as (conn, _):
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS matches (
                uid TEXT PRIMARY KEY,
                comp TEXT NOT NULL,
                date TEXT NOT NULL,
                status TEXT NOT NULL,
                home TEXT NOT NULL,
                away TEXT NOT NULL,
                home_full TEXT NOT NULL,
                away_full TEXT NOT NULL,
                hg INTEGER,
                ag INTEGER,
                source TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS provider_state (
                provider TEXT PRIMARY KEY,
                cooldown_until TEXT,
                last_error TEXT,
                updated_at TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                match_uid TEXT NOT NULL,
                comp TEXT NOT NULL,
                match_date TEXT NOT NULL,
                home TEXT NOT NULL,
                away TEXT NOT NULL,
                market TEXT NOT NULL,
                pick_label TEXT NOT NULL,
                prob REAL NOT NULL,
                conf REAL NOT NULL,
                tier TEXT NOT NULL,
                fair_odds REAL,
                best_odds REAL,
                outcome TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                settled_at TEXT,
                PRIMARY KEY (match_uid, market)
            )
        """)


def make_match_uid(comp: str, utc_date, home: str, away: str) -> str:
    """Provider-neutral match ID so switching APIs never duplicates or splits history."""
    day = pd.Timestamp(utc_date).tz_convert("UTC").strftime("%Y-%m-%d") if pd.Timestamp(utc_date).tzinfo else str(utc_date)[:10]
    return f"{comp}:{day}:{team_slug(home)}:{team_slug(away)}"


def upsert_matches(df: pd.DataFrame, source: str) -> int:
    """Insert or update normalized matches in the database."""
    if df is None or df.empty:
        return 0
    init_db()
    now_iso = pd.Timestamp.now(tz="UTC").isoformat()
    rows = []
    for r in df.itertuples():
        home = canonical_team(r.home)
        away = canonical_team(r.away)
        date_iso = pd.Timestamp(r.date).tz_convert("UTC").isoformat() if pd.Timestamp(r.date).tzinfo else pd.Timestamp(r.date, tz="UTC").isoformat()
        uid = make_match_uid(r.comp, date_iso, home, away)
        hg = None if pd.isna(r.hg) else int(r.hg)
        ag = None if pd.isna(r.ag) else int(r.ag)
        rows.append((
            uid, r.comp, date_iso, r.status, home, away,
            str(getattr(r, "home_full", home) or home),
            str(getattr(r, "away_full", away) or away),
            hg, ag, source, now_iso,
        ))

    with _conn() as (conn, ph):
        cur = conn.cursor()
        sql = f"""
            INSERT INTO matches (uid, comp, date, status, home, away, home_full, away_full, hg, ag, source, updated_at)
            VALUES ({','.join([ph] * 12)})
            ON CONFLICT (uid) DO UPDATE SET
                date = excluded.date,
                status = excluded.status,
                home_full = excluded.home_full,
                away_full = excluded.away_full,
                hg = COALESCE(excluded.hg, matches.hg),
                ag = COALESCE(excluded.ag, matches.ag),
                source = excluded.source,
                updated_at = excluded.updated_at
        """
        cur.executemany(sql, rows)
    return len(rows)


def load_stored_matches() -> pd.DataFrame:
    """Load all persisted matches as a DataFrame matching COLS."""
    init_db()
    with _conn() as (conn, _):
        cur = conn.cursor()
        cur.execute("SELECT uid, comp, date, status, home, away, home_full, away_full, hg, ag FROM matches ORDER BY date ASC")
        data = cur.fetchall()
    if not data:
        return pd.DataFrame(columns=COLS)
    df = pd.DataFrame(data, columns=COLS)
    df["date"] = pd.to_datetime(df["date"], utc=True)
    return df


def last_sync_age_hours() -> float | None:
    """Return age in hours of the most recently updated match row, or None if empty."""
    init_db()
    with _conn() as (conn, _):
        cur = conn.cursor()
        cur.execute("SELECT MAX(updated_at) FROM matches")
        row = cur.fetchone()
    if not row or not row[0]:
        return None
    ts = pd.Timestamp(row[0])
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    return float((pd.Timestamp.now(tz="UTC") - ts).total_seconds() / 3600.0)


def is_in_cooldown(provider: str) -> tuple[bool, str | None]:
    """Check whether a provider is currently in circuit-breaker cooldown."""
    init_db()
    with _conn() as (conn, ph):
        cur = conn.cursor()
        cur.execute(f"SELECT cooldown_until, last_error FROM provider_state WHERE provider = {ph}", (provider,))
        row = cur.fetchone()
    if not row or not row[0]:
        return False, None
    until = pd.Timestamp(row[0])
    if until.tzinfo is None:
        until = until.tz_localize("UTC")
    if until > pd.Timestamp.now(tz="UTC"):
        return True, row[1]
    return False, None


def set_cooldown(provider: str, minutes: int, error: str) -> None:
    """Put a provider into cooldown for `minutes` after a failure or rate limit."""
    init_db()
    now = pd.Timestamp.now(tz="UTC")
    until = (now + pd.Timedelta(minutes=minutes)).isoformat()
    with _conn() as (conn, ph):
        cur = conn.cursor()
        cur.execute(
            f"""
            INSERT INTO provider_state (provider, cooldown_until, last_error, updated_at)
            VALUES ({ph}, {ph}, {ph}, {ph})
            ON CONFLICT (provider) DO UPDATE SET
                cooldown_until = excluded.cooldown_until,
                last_error = excluded.last_error,
                updated_at = excluded.updated_at
            """,
            (provider, until, str(error)[:300], now.isoformat()),
        )


def clear_cooldown(provider: str) -> None:
    init_db()
    now = pd.Timestamp.now(tz="UTC").isoformat()
    with _conn() as (conn, ph):
        cur = conn.cursor()
        cur.execute(
            f"""
            INSERT INTO provider_state (provider, cooldown_until, last_error, updated_at)
            VALUES ({ph}, NULL, NULL, {ph})
            ON CONFLICT (provider) DO UPDATE SET
                cooldown_until = NULL,
                last_error = NULL,
                updated_at = excluded.updated_at
            """,
            (provider, now),
        )


def list_provider_states() -> list[dict]:
    init_db()
    with _conn() as (conn, _):
        cur = conn.cursor()
        cur.execute("SELECT provider, cooldown_until, last_error, updated_at FROM provider_state ORDER BY provider")
        rows = cur.fetchall()
    return [
        {"provider": r[0], "cooldown_until": r[1], "last_error": r[2], "updated_at": r[3]}
        for r in rows
    ]


def log_predictions(picks: list[dict]) -> None:
    """Persist today's safest picks so they can be graded once matches finish."""
    if not picks:
        return
    init_db()
    now_iso = pd.Timestamp.now(tz="UTC").isoformat()
    rows = []
    for c in picks:
        p = c["p"]
        uid = make_match_uid(p["comp"], p["date_utc"], p["home"], p["away"])
        fair = round(1.0 / c["prob"], 2) if c["prob"] > 0.01 else None
        best_odds = p["odds"].get(c["label"]) if p.get("odds") else None
        rows.append((
            uid, p["comp"], str(p["date_utc"]), p["home"], p["away"],
            c["label"], c["pick_pretty"], float(c["prob"]), float(c["conf"]),
            c["tier"], fair, best_odds, "pending", now_iso,
        ))
    with _conn() as (conn, ph):
        cur = conn.cursor()
        cur.executemany(
            f"""
            INSERT INTO predictions (
                match_uid, comp, match_date, home, away, market, pick_label,
                prob, conf, tier, fair_odds, best_odds, outcome, created_at
            ) VALUES ({','.join([ph] * 14)})
            ON CONFLICT (match_uid, market) DO UPDATE SET
                prob = excluded.prob,
                conf = excluded.conf,
                tier = excluded.tier,
                fair_odds = excluded.fair_odds,
                best_odds = COALESCE(excluded.best_odds, predictions.best_odds)
            """,
            rows,
        )


def settle_predictions(df: pd.DataFrame) -> int:
    """Grade pending predictions against finished matches in `df`."""
    if df is None or df.empty:
        return 0
    init_db()
    fin = df[df["status"] == "FINISHED"].dropna(subset=["hg", "ag"])
    if fin.empty:
        return 0
    scores = {}
    for r in fin.itertuples():
        uid = make_match_uid(r.comp, r.date, r.home, r.away)
        scores[uid] = (int(r.hg), int(r.ag))

    with _conn() as (conn, ph):
        cur = conn.cursor()
        cur.execute("SELECT match_uid, market FROM predictions WHERE outcome = 'pending'")
        pending = cur.fetchall()
        updates = []
        now_iso = pd.Timestamp.now(tz="UTC").isoformat()
        for uid, market in pending:
            if uid in scores:
                hg, ag = scores[uid]
                outcome = settle_market(market, hg, ag)
                updates.append((outcome, now_iso, uid, market))
        if updates:
            cur.executemany(
                f"UPDATE predictions SET outcome = {ph}, settled_at = {ph} WHERE match_uid = {ph} AND market = {ph}",
                updates,
            )
    return len(updates)


def load_prediction_history(limit: int = 200) -> pd.DataFrame:
    """Return logged predictions ordered newest first."""
    init_db()
    cols = [
        "match_uid", "comp", "match_date", "home", "away", "market",
        "pick_label", "prob", "conf", "tier", "fair_odds", "best_odds", "outcome", "created_at",
    ]
    with _conn() as (conn, ph):
        cur = conn.cursor()
        cur.execute(
            f"SELECT {','.join(cols)} FROM predictions ORDER BY match_date DESC, conf DESC LIMIT {ph}",
            (limit,),
        )
        rows = cur.fetchall()
    return pd.DataFrame(rows, columns=cols)
<<<<<<< HEAD


def coverage_by_comp() -> dict[str, dict]:
    """Per-competition coverage: finished matches stored, newest finished date, upcoming fixtures."""
    init_db()
    with _conn() as (conn, _):
        cur = conn.cursor()
        cur.execute(
            "SELECT comp, "
            "SUM(CASE WHEN status = 'FINISHED' THEN 1 ELSE 0 END), "
            "MAX(CASE WHEN status = 'FINISHED' THEN date END), "
            "SUM(CASE WHEN status <> 'FINISHED' THEN 1 ELSE 0 END) "
            "FROM matches GROUP BY comp"
        )
        rows = cur.fetchall()
    return {
        r[0]: {"finished": int(r[1] or 0), "last_finished": r[2], "upcoming": int(r[3] or 0)}
        for r in rows
    }
=======
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
