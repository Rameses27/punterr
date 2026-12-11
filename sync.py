"""Headless sync & prediction job for GitHub Actions + Neon PostgreSQL."""
from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv
import pandas as pd

import db
import live
import model as M
from config import ALL, TZ
from data import load_matches
from demo import demo_data
from odds import load_odds, match_prices

DONE = {"FINISHED", "POSTPONED", "CANCELLED", "SUSPENDED", "AWARDED"}


def run_sync(
    days_ahead: int = 2,
    backtest_windows: tuple[int, ...] = (30, 60, 90, 120),
    force_refresh: bool = True,
    use_demo: bool = False,
) -> dict:
    load_dotenv()
    fd_key = os.environ.get("FOOTBALL_DATA_KEY", "").strip()
    high_key = os.environ.get("HIGHLIGHTLY_KEY", "").strip()
    okey = os.environ.get("ODDS_API_KEY", "").strip()

    if use_demo:
        df, warns, sources = demo_data(), [], ["Demo synthetic data"]
    else:
        df, warns, sources = load_matches(fd_key=fd_key, high_key=high_key, force_refresh=force_refresh)

    now_utc = pd.Timestamp.now(tz="UTC")
    model = M.fit(df, now_utc)

    df = df.copy()
    df["local"] = df["date"].dt.tz_convert(TZ)
    today_local = pd.Timestamp.now(tz=TZ).date()
    target_dates = {today_local + pd.Timedelta(days=offset) for offset in range(-1, days_ahead + 1)}

    fx = df[df["local"].dt.date.isin(target_dates)].sort_values("date")

    board_by_key: dict[tuple, dict] = {}
    events: list[dict] = []
    if not use_demo and len(fx):
        comps = tuple(sorted(fx["comp"].unique()))
        for d in sorted(target_dates):
            b0, b1 = live.window(d)
            rows, _ = live.load_board(comps, b0, b1)
            for r in rows:
                board_by_key[(r["comp"], r["home"], r["away"])] = r
        if okey:
            events, owarns = load_odds(okey, comps)
            warns.extend(owarns)

    pred_rows: list[dict] = []
    today_picks: list[dict] = []
    skipped = 0

    for r in fx.itertuples():
        if r.status in DONE and r.local.date() != today_local:
            continue
        if not (model.knows(r.home) and model.knows(r.away)):
            skipped += 1
            continue

        lh, la = model.lambdas(r.home, r.away)
        P = M.score_matrix(lh, la)
        markets = M.markets_for(P)
        factor, n = M.data_factor(model, r.home, r.away)
        agree_mult, agree_label = M.model_agreement(model, r.home, r.away, markets)
        flags: list[str] = []
        if n < 8:
            flags.append("limited recent data")
        for t in (r.home, r.away):
            if M.short_rest(model, t, r.date):
                flags.append(f"{t} played in the last 3 days")
        rest_mult = 0.97 if any("played" in f for f in flags) else 1.0
        final_factor = min(1.0, factor * rest_mult * agree_mult)

        espn_p = (board_by_key.get((r.comp, r.home, r.away)) or {}).get("prices", {})
        api_p = match_prices(events, (r.home, r.home_full), (r.away, r.away_full), r.date) if events else {}
        odds = {k: float(max(espn_p.get(k, 0), api_p.get(k, 0))) for k in set(espn_p) | set(api_p) if max(espn_p.get(k, 0), api_p.get(k, 0)) > 0}

        best = M.best_pick(markets, 0.93)
        best_label = best[1] if best else None
        best_pretty = M.pretty(best_label, r.home, r.away) if best_label else None
        best_prob = float(best[2]) if best else None
        best_conf = float(min(0.99, best_prob * final_factor)) if best_prob is not None else None
        best_tier = M.tier(best_conf) if best_conf is not None else None

        uid = db.make_match_uid(r.comp, r.date, r.home, r.away)
        local_date_str = r.local.strftime("%Y-%m-%d")

        formatted_markets = []
        for g, lbl, pr in markets:
            o = odds.get(lbl)
            formatted_markets.append({
                "group": g,
                "label": lbl,
                "pretty": M.pretty(lbl, r.home, r.away),
                "prob": round(float(pr), 5),
                "fair_odds": round(1.0 / pr, 2) if pr > 0.001 else None,
                "best_odds": float(o) if o else None,
                "edge": round(float(pr * o - 1.0), 4) if o else None,
            })

        ah_list = [
            {
                "label": M.pretty(a["label"], r.home, r.away),
                "raw_label": a["label"],
                "fair_prob": round(float(a["fair_prob"]), 5),
                "win": round(float(a["win"]), 5),
                "half_win": round(float(a["half_win"]), 5),
                "push": round(float(a["push"]), 5),
                "fair_odds": round(1.0 / a["fair_prob"], 2) if a["fair_prob"] > 0.01 else None,
            }
            for a in M.asian_handicap_for(P)
        ]

        scores_list = [{"score": s, "prob": round(float(pr), 5)} for s, pr in M.top_scores(P, k=6)]
        appeal = float(model.rating(r.home) + model.rating(r.away))

        pred_rows.append({
            "match_uid": uid,
            "comp": r.comp,
            "league_name": ALL.get(r.comp, r.comp),
            "local_date": local_date_str,
            "date_utc": r.date.isoformat(),
            "kickoff_local": r.local.strftime("%H:%M"),
            "status": r.status,
            "home": r.home,
            "away": r.away,
            "home_full": str(getattr(r, "home_full", r.home) or r.home),
            "away_full": str(getattr(r, "away_full", r.away) or r.away),
            "lh": round(float(lh), 4),
            "la": round(float(la), 4),
            "factor": round(float(final_factor), 4),
            "n_recent": int(n),
            "agree": agree_label,
            "flags": flags,
            "appeal": round(appeal, 2),
            "is_top": False,
            "best_label": best_label,
            "best_pretty": best_pretty,
            "best_prob": round(best_prob, 5) if best_prob is not None else None,
            "best_conf": round(best_conf, 5) if best_conf is not None else None,
            "best_tier": best_tier,
            "markets": formatted_markets,
            "ah": ah_list,
            "scores": scores_list,
            "odds": odds,
        })

        if not use_demo and r.local.date() == today_local and r.status not in DONE and best:
            today_picks.append({
                "p": {
                    "comp": r.comp,
                    "date_utc": r.date,
                    "home": r.home,
                    "away": r.away,
                    "odds": odds,
                },
                "label": best_label,
                "pick_pretty": best_pretty,
                "prob": best_prob,
                "conf": best_conf,
                "tier": best_tier,
            })

    # Mark top 3 most appealing matches per local_date
    by_date: dict[str, list[dict]] = {}
    for p in pred_rows:
        by_date.setdefault(p["local_date"], []).append(p)
    for date_items in by_date.values():
        for p in sorted(date_items, key=lambda x: -x["appeal"])[:3]:
            p["is_top"] = True

    n_preds = db.upsert_daily_predictions(pred_rows)

    if today_picks:
        today_picks.sort(key=lambda c: -c["conf"])
        db.log_predictions(today_picks[:10])

    backtest_counts = {}
    for d in backtest_windows:
        res = M.backtest(df, now_utc, days=d)
        if res:
            db.upsert_backtest_run(d, res)
            backtest_counts[d] = res["n"]

    return {
        "backend": db.db_backend_label(),
        "sources": sources,
        "total_matches": len(df),
        "predictions_written": n_preds,
        "skipped": skipped,
        "today_logged": min(10, len(today_picks)),
        "backtests": backtest_counts,
        "warnings": warns,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync football data and compute model predictions.")
    parser.add_argument("--days-ahead", type=int, default=2, help="Days ahead to precompute predictions for.")
    parser.add_argument("--no-force", action="store_true", help="Use cached DB matches if fresh.")
    parser.add_argument("--demo", action="store_true", help="Use synthetic demo data.")
    args = parser.parse_args()

    summary = run_sync(
        days_ahead=args.days_ahead,
        force_refresh=not args.no_force,
        use_demo=args.demo,
    )
    print("Sync complete:", summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
