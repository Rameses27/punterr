import json
from pathlib import Path

import pandas as pd
import pytest

import live
import model as M

SAMPLE = json.loads((Path(__file__).parent / "espn_sample.json").read_text())


def test_american_to_decimal():
    assert live.american_to_decimal("+160") == 2.60
    assert live.american_to_decimal("-135") == 1.74
    assert live.american_to_decimal("-110") == 1.91
    assert live.american_to_decimal("EVEN") == 2.0
    assert live.american_to_decimal("n/a") is None
    assert live.american_to_decimal(None) is None


def test_parse_scoreboard_prices_status_and_events():
    rows = {r["id"]: r for r in live.parse_scoreboard(SAMPLE, "EL")}
    assert len(rows) == 4                      # the broken event is skipped, not fatal

    pre = rows["espn-401915511"]
    assert pre["status"] == "TIMED" and pre["hg"] is None
    assert pre["home"] == "Anderlecht" and pre["away"] == "Hoffenheim"
    px = pre["prices"]
    assert px["Home win"] == 2.60 and px["Draw"] == 3.80 and px["Away win"] == 2.50
    assert px["Over 3.5 goals"] == 2.30 and px["Under 3.5 goals"] == 1.62
    assert "Home +0.5" not in px                # only 1.5 / 2.5 spread lines map to our markets

    lv = rows["espn-900001"]
    assert lv["status"] == "IN_PLAY" and lv["minute"] == "63'" and (lv["hg"], lv["ag"]) == (2, 1)
    kinds = [(e["kind"], e["side"], e["note"]) for e in lv["events"]]
    assert kinds == [("goal", "home", ""), ("yellow", "away", ""), ("goal", "away", "penalty")]

    assert rows["espn-900002"]["minute"] == "HT" and rows["espn-900002"]["status"] == "IN_PLAY"
    assert rows["espn-900003"]["status"] == "FINISHED" and rows["espn-900003"]["hg"] == 3


def test_pick_state_live_and_final():
    assert live.pick_state("Home win", 2, 1, "IN_PLAY") == "winning"
    assert live.pick_state("Away win", 2, 1, "IN_PLAY") == "losing"
    assert live.pick_state("Over 2.5 goals", 2, 1, "IN_PLAY") == "winning"
    assert live.pick_state("Home win", 2, 1, "FINISHED") == "won"
    assert live.pick_state("Home win", 0, 1, "FINISHED") == "lost"
    assert live.pick_state("Home win", None, None, "TIMED") == "pending"


def test_window_covers_neighbouring_days():
    assert live.window("2026-12-09") == ("20261208", "20261210")
