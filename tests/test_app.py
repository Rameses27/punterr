"""End-to-end run of the Streamlit app with the network replaced by fixtures."""
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import data
import live
from demo import demo_data

APP = str(__import__("pathlib").Path(__file__).resolve().parents[1] / "app.py")


def _history():
    df = demo_data(seed=3)
    # add a worldwide league (MLS) so the World scope has something to show
    mls = df[df.comp == "PL"].copy()
    mls["comp"] = "USA"
    for col in ("home", "away", "home_full", "away_full"):
        mls[col] = "US " + mls[col].astype(str)
    mls["id"] = "usa-" + mls["id"].astype(str)
    return pd.concat([df, mls], ignore_index=True)


@pytest.fixture
def app(monkeypatch, tmp_path):
    import db
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("APP_PASSWORD", raising=False)
    monkeypatch.setattr(db, "_LOCAL_DB", tmp_path / "t.db")
    df = _history()
    monkeypatch.setattr(data, "load_matches", lambda **kw: (df, ["Example provider note"], ["Test source"]))

    def board(comps, d0, d1):
        today = df[(df.status != "FINISHED")]
        rows = []
        for i, r in enumerate(today.itertuples()):
            if r.comp not in comps:
                continue
            live_now = i % 7 == 0
            rows.append(dict(
                id=f"b{i}", comp=r.comp, league=r.comp, date=r.date, status="IN_PLAY" if live_now else "TIMED",
                minute="63'" if live_now else "", home=r.home, away=r.away,
                hg=1 if live_now else None, ag=0 if live_now else None, venue="", venue_country="",
                events=[dict(kind="goal", minute="12'", player="A. Striker", side="home", note="")] if live_now else [],
                prices={"Home win": 1.9, "Draw": 3.4, "Away win": 4.2, "Over 2.5 goals": 1.85, "Under 2.5 goals": 1.95},
                link=""))
        return rows, []

    monkeypatch.setattr(live, "load_board", board)
    return AppTest.from_file(APP, default_timeout=240)


def test_full_app_with_live_and_world(app):
    at = app.run()
    assert not at.exception, [e.value for e in at.exception]
    html = " ".join(m.value for m in at.markdown)
    assert "Safest picks" in html and "x slip" in html
    assert "live-dot" in html or "LIVE" in html            # live strip / live badge on a pick
    assert any("US " in m.value for m in at.markdown) or any("US " in str(d.value) for d in at.dataframe)


def test_world_scope_can_be_switched_off(app):
    at = app.run()
    at.multiselect[0].set_value(["Top 5"]).run()
    assert not at.exception, [e.value for e in at.exception]
    assert not any("US Club" in m.value for m in at.markdown)


def test_slip_buttons_swap_and_lock(app):
    at = app.run()
    bans = [b for b in at.button if (b.key or "").startswith("ban")]
    assert bans, "expected swap buttons on the slips"
    bans[0].click().run()
    assert not at.exception
    locks = [b for b in at.button if (b.key or "").startswith("lock")]
    locks[0].click().run()
    assert not at.exception
