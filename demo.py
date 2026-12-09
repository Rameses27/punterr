"""Synthetic data so the app can be tried without any API key."""
import numpy as np
import pandas as pd

from config import EUROPE, TOP5


def demo_data(seed=7):
    rng = np.random.default_rng(seed)
    now = pd.Timestamp.now(tz="UTC")
    today = now.normalize()
    leagues = {c: [f"{c} Club {i + 1}" for i in range(20)] for c in TOP5}
    strength = {t: (rng.normal(0, 0.25), rng.normal(0, 0.25)) for ts in leagues.values() for t in ts}
    pools = dict(leagues)
    pools["CL"] = [t for ts in leagues.values() for t in ts[:4]]
    pools["EL"] = [t for ts in leagues.values() for t in ts[4:7]]
    pools["UECL"] = [t for ts in leagues.values() for t in ts[7:9]]
    rows = []

    def add(comp, h, a, when, done):
        ah, dh = strength[h]
        aa, da = strength[a]
        hg = int(rng.poisson(np.exp(0.15 + 0.3 + ah - da))) if done else None
        ag = int(rng.poisson(np.exp(0.15 + aa - dh))) if done else None
        rows.append(dict(
            id=f"demo-{len(rows)}",
            comp=comp,
            date=when,
            status="FINISHED" if done else "TIMED",
            home=h,
            away=a,
            home_full=h,
            away_full=a,
            hg=hg,
            ag=ag,
        ))

    for comp, teams in pools.items():
        if comp not in EUROPE and comp not in TOP5:
            continue
        n_games = 380 if comp in TOP5 else 100
        for _ in range(n_games):
            h, a = rng.choice(teams, 2, replace=False)
            add(comp, h, a, now - pd.Timedelta(days=int(rng.integers(2, 330))), True)
        picks = rng.permutation(teams)[:6]
        for k in range(3):
            add(comp, picks[2 * k], picks[2 * k + 1], today + pd.Timedelta(hours=13 + 2 * k), False)
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"], utc=True)
    return df
