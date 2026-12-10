import pandas as pd
import pytest

import db
import model as M
from demo import demo_data
from normalize import canonical_team, similarity


def test_canonical_team_cross_provider():
    assert canonical_team("Manchester United FC") == "Man United"
    assert canonical_team("Man Utd") == "Man United"
    assert canonical_team("FC Internazionale Milano") == "Inter Milan"
    assert canonical_team("Paris Saint-Germain FC") == "PSG"
    assert similarity(("Man United", "Manchester United FC"), "Manchester United") == 1.0


def test_model_fit_and_asian_handicap_probs():
    df = demo_data(seed=42)
    now = pd.Timestamp.now(tz="UTC")
    m = M.fit(df, now)
    sample = df[df.status != "FINISHED"].iloc[0]
    lh, la = m.lambdas(sample.home, sample.away)
    P = M.score_matrix(lh, la)
    assert P.shape == (11, 11)
    assert pytest.approx(P.sum(), rel=1e-6) == 1.0

    ah = M.asian_handicap_for(P)
    assert len(ah) == 20
    for row in ah:
        total = row["win"] + row["half_win"] + row["push"] + row["half_loss"] + row["loss"]
        assert pytest.approx(total, abs=1e-6) == 1.0
        assert 0.0 <= row["fair_prob"] <= 1.0

    mult, label = M.model_agreement(m, sample.home, sample.away, M.markets_for(P))
    assert 0.9 <= mult <= 1.05
    assert label in ("High", "Moderate", "Split")


def test_settle_market_asian_handicap_and_dnb():
    assert M.settle_market("Home AH -1", 2, 1) == "push"
    assert M.settle_market("Home AH -1", 3, 1) == "won"
    assert M.settle_market("Home AH -0.75", 2, 1) == "half_win"
    assert M.settle_market("Home AH -0.25", 1, 1) == "half_loss"
    assert M.settle_market("Home AH +0.25", 1, 1) == "half_win"
    assert M.settle_market("Draw no bet: Home", 1, 1) == "push"
    assert M.settle_market("Draw no bet: Home", 2, 1) == "won"


def test_db_roundtrip_and_settlement(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(db, "_LOCAL_DB", tmp_path / "test.db")
    db.init_db()

    now = pd.Timestamp.now(tz="UTC")
    rows = pd.DataFrame([
        dict(
            id="1", comp="PL", date=now, status="TIMED",
            home="Manchester United FC", away="Arsenal FC",
            home_full="Manchester United FC", away_full="Arsenal FC", hg=None, ag=None,
        )
    ])
    assert db.upsert_matches(rows, "football-data.org") == 1
    stored = db.load_stored_matches()
    assert len(stored) == 1
    assert stored.iloc[0]["home"] == "Man United"

    db.log_predictions([dict(
        p=dict(comp="PL", date_utc=now, home="Man United", away="Arsenal FC", odds={}),
        label="Home AH -1",
        pick_pretty="Man United AH -1",
        prob=0.62,
        conf=0.60,
        tier="Lower confidence",
    )])

    finished = rows.copy()
    finished["status"] = "FINISHED"
    finished["hg"] = 2
    finished["ag"] = 1
    db.upsert_matches(finished, "espn")
    settled_count = db.settle_predictions(db.load_stored_matches())
    assert settled_count == 1
    hist = db.load_prediction_history()
    assert hist.iloc[0]["outcome"] == "push"

    db.set_cooldown("football-data.org", 15, "HTTP 429")
    cool, err = db.is_in_cooldown("football-data.org")
    assert cool is True
    assert "429" in err


<<<<<<< HEAD
def _preds(n=24, factor=0.95, odds=None):
    df = demo_data(seed=42)
    m = M.fit(df, pd.Timestamp.now(tz="UTC"))
    preds = []
    for i, r in enumerate(df[df.status != "FINISHED"].itertuples()):
        if i >= n or not (m.knows(r.home) and m.knows(r.away)):
            continue
        lh, la = m.lambdas(r.home, r.away)
        P = M.score_matrix(lh, la)
        mk = M.markets_for(P)
        preds.append(dict(comp=r.comp, home=r.home, away=r.away, time="15:00", markets=mk, factor=factor,
                          odds=odds(mk) if odds else {}))
    return preds


def test_tickets_reach_their_target_odds_honestly():
    tickets = M.build_odds_tickets(_preds(), targets=(2.0, 5.0, 10.0))
    assert [t["target"] for t in tickets] == [2, 5, 10]
    for tk in tickets:
        assert tk["ok"], tk["reason"]
        assert tk["target"] * 0.92 - 0.01 <= tk["total_odds"] <= tk["target"] * 1.30 + 0.01
        ids = [leg["match_idx"] for leg in tk["legs"]]
        assert len(ids) == len(set(ids))                       # one leg per match
        assert pytest.approx(tk["total_odds"], abs=0.05) == pytest.approx(
            __import__("math").prod(l["odds"] for l in tk["legs"]), abs=0.05)
        # win chance is roughly 1 / odds, never a "sure thing"
        assert tk["joint_prob"] < 0.6


def test_ticket_says_so_when_it_cannot_reach_the_target():
    tickets = M.build_odds_tickets(_preds(n=2), targets=(10.0,))
    assert tickets[0]["ok"] is False and "10x" in tickets[0]["reason"]


def test_ticket_lock_ban_and_real_prices():
    preds = _preds(odds=lambda mk: {l: round(1 / p * 1.04, 2) for g, l, p in mk if g in ("Result", "Total goals")})
    tk = M.build_odds_tickets(preds, targets=(5.0,), price_mode="real")[0]
    assert tk["ok"] and tk["basis"] == "Bookmaker prices"
    keep, drop = tk["legs"][0], tk["legs"][1]
    again = M.build_odds_tickets(
        preds, targets=(5.0,), price_mode="real",
        locked={5: {(keep["match_idx"], keep["label"])}}, banned={5: {(drop["match_idx"], drop["label"])}})[0]
    keys = {(l["match_idx"], l["label"]) for l in again["legs"]}
    assert (keep["match_idx"], keep["label"]) in keys
    assert (drop["match_idx"], drop["label"]) not in keys
    # "bookmaker only" never invents prices
    assert M.build_odds_tickets(_preds(), targets=(5.0,), price_mode="real")[0]["ok"] is False
=======
def test_build_odds_tickets():
    df = demo_data(seed=42)
    now = pd.Timestamp.now(tz="UTC")
    m = M.fit(df, now)
    fx = df[df.status != "FINISHED"].head(12)
    preds = []
    for r in fx.itertuples():
        if not (m.knows(r.home) and m.knows(r.away)):
            continue
        lh, la = m.lambdas(r.home, r.away)
        P = M.score_matrix(lh, la)
        preds.append(dict(
            comp=r.comp, home=r.home, away=r.away, time="15:00",
            markets=M.markets_for(P), factor=0.95, odds={},
        ))
    tickets = M.build_odds_tickets(preds, targets=(2.0, 5.0, 10.0))
    assert len(tickets) == 3
    for tk in tickets:
        match_ids = [leg["match_idx"] for leg in tk["legs"]]
        assert len(match_ids) == len(set(match_ids))
        prod = 1.0
        for leg in tk["legs"]:
            prod *= leg["odds"]
        assert pytest.approx(tk["total_odds"], abs=0.05) == prod
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
