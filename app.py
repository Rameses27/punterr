import hmac
import os

from dotenv import load_dotenv
import pandas as pd
import streamlit as st

import db
import live
import model as M
import ui
from config import ALL, EUROPE, OTHERS, TOP5, TZ, WORLD
from data import load_matches
from demo import demo_data
from odds import load_odds, match_prices

load_dotenv()
st.set_page_config(page_title="Football Predictor", page_icon="⚽", layout="wide")
ui.inject_css()

DONE = ["FINISHED", "POSTPONED", "CANCELLED", "SUSPENDED", "AWARDED"]
SCOPES = {"Europe": EUROPE, "Top 5": TOP5, "Other top leagues": OTHERS, "World": WORLD}
TARGETS = (2.0, 5.0, 10.0)
PRICE_MODES = {"Auto (real prices first)": "auto", "Bookmaker prices only": "real", "Allow model fair odds": "any"}
ss = st.session_state


# ------------------------------------------------------------------ access
def gate():
    pw = os.environ.get("APP_PASSWORD", "")
    if not pw or ss.get("ok"):
        return
    ui.hero("Private", "Football Predictor", "Enter the password to continue")
    entered = st.text_input("Password", type="password")
    if entered and hmac.compare_digest(entered, pw):
        ss.ok = True
        st.rerun()
    if entered:
        st.error("Wrong password.")
    st.stop()


gate()


# ------------------------------------------------------------------ cached work
@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load_demo():
    return demo_data(), [], ["Demo synthetic data"]


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def fit_model(df):
    return M.fit(df, pd.Timestamp.now(tz="UTC"))


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def run_check(df, days):
    return M.backtest(df, pd.Timestamp.now(tz="UTC"), days)


fd_key = os.environ.get("FOOTBALL_DATA_KEY", "").strip()
high_key = os.environ.get("HIGHLIGHTLY_KEY", "").strip()
okey = os.environ.get("ODDS_API_KEY", "").strip()
apifb_key = os.environ.get("API_FOOTBALL_KEY", "").strip()
fotmob_enabled = os.environ.get("ENABLE_FOTMOB", "1").strip() != "0"
sofascore_enabled = os.environ.get("ENABLE_SOFASCORE", "1").strip() != "0"

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### Controls")
    day = st.date_input("Date", value=pd.Timestamp.now(tz=TZ).date())
    scopes = st.multiselect("Competitions", list(SCOPES), default=list(SCOPES),
                            help="World = about 30 leagues across Europe, the Americas, Asia, Africa and Australia.")
    min_conf = st.slider("Minimum confidence", 50, 90, 65, step=5, format="%d%%")
    hide_short = st.checkbox("Hide near-certain picks (over 93%)", value=True,
                             help="Markets like Over 0.5 goals nearly always win but pay almost nothing.")
    st.markdown("### Slips (2x · 5x · 10x)")
    price_label = st.radio("Prices", list(PRICE_MODES), index=0,
                           help="Real prices come from ESPN (DraftKings) and The Odds API when a key is set.")
    strict = st.checkbox("Strict quality filter", value=True,
                         help="Only matches with enough recent results for both teams and models that agree.")
    st.markdown("### Live")
    refresh_s = st.select_slider("Refresh every (seconds)", options=[30, 60, 90, 120], value=60)
    st.markdown("### Data")
    use_demo = st.checkbox("Demo mode (synthetic data)", value=os.environ.get("DEMO_MODE") == "1")
    force_sync = st.button("Refresh stored data now", width="stretch")

with st.spinner("Loading match data and fitting the model (the first run can take a few minutes)..."):
    try:
        if use_demo:
            df, warns, sources = load_demo()
        else:
            df, warns, sources = load_matches(fd_key=fd_key, high_key=high_key, force_refresh=force_sync)
    except Exception as e:
        ui.hero("Error", "Could not load match data", "")
        st.error(f"{e}")
        st.info("Tip: tick 'Demo mode' in the sidebar to try the app offline.")
        st.stop()
    model = fit_model(df)

if warns:
    with st.sidebar.expander(f"Provider notes ({len(warns)})"):
        for w in warns:
            st.caption(w)

# ------------------------------------------------------------------ predictions
df = df.copy()
df["local"] = df.date.dt.tz_convert(TZ)
allowed = set().union(*[set(SCOPES[s]) for s in scopes]) if scopes else set()
fx = df[(~df.status.isin(DONE)) & (df.local.dt.date == day) & (df.comp.isin(allowed))].sort_values("date")


def _fallback_board_from_fx(fx_df) -> list[dict]:
    out = []
    for r in fx_df.itertuples():
        out.append({
            "id": f"db-{r.Index}",
            "comp": r.comp,
            "league": ALL.get(r.comp, r.comp),
            "date": r.date,
            "status": getattr(r, "status", "TIMED") or "TIMED",
            "minute": "",
            "home": r.home,
            "away": r.away,
            "hg": getattr(r, "hg", None),
            "ag": getattr(r, "ag", None),
            "venue": "",
            "venue_country": "",
            "events": [],
            "prices": {},
            "link": "",
        })
    return out


board_rows, board_notes = [], []
if not use_demo and len(fx):
    b0, b1 = live.window(day)
    board_rows, board_notes = live.load_board(tuple(sorted(fx.comp.unique())), b0, b1)
board_by_key = {(r["comp"], r["home"], r["away"]): r for r in board_rows}

events = []
if okey and not use_demo and len(fx):
    events, owarns = load_odds(okey, tuple(sorted(fx.comp.unique())))
    for w in owarns:
        st.sidebar.caption(w)

preds, skipped = [], 0
for r in fx.itertuples():
    if not (model.knows(r.home) and model.knows(r.away)):
        skipped += 1
        continue
    try:
        lh, la = model.lambdas(r.home, r.away, comp=r.comp)
    except TypeError:
        lh, la = model.lambdas(r.home, r.away)
    rho = getattr(model, "rho", getattr(M, "DEFAULT_RHO", -0.08))
    try:
        P = M.score_matrix(lh, la, rho=rho)
    except TypeError:
        P = M.score_matrix(lh, la)
    markets = M.markets_for(P)
    factor, n = M.data_factor(model, r.home, r.away)
    agree_mult, agree_label = M.model_agreement(model, r.home, r.away, markets)
    flags = []
    if n < 8:
        flags.append("limited recent data")
    for t in (r.home, r.away):
        if M.short_rest(model, t, r.date):
            flags.append(f"{t} played in the last 3 days")
    rest_mult = 0.97 if any("played" in f for f in flags) else 1.0
    espn_p = (board_by_key.get((r.comp, r.home, r.away)) or {}).get("prices", {})
    api_p = match_prices(events, (r.home, r.home_full), (r.away, r.away_full), r.date) if events else {}
    odds = {k: max(espn_p.get(k, 0), api_p.get(k, 0)) for k in set(espn_p) | set(api_p)}
    if hasattr(M, "blend_market_odds") and odds:
        markets = M.blend_market_odds(markets, odds, weight=0.20)
    preds.append(dict(
        key=f"{r.comp}|{r.home}|{r.away}", comp=r.comp, home=r.home, away=r.away,
        date_utc=r.date, time=r.local.strftime("%H:%M"), lh=lh, la=la, markets=markets,
        ah=M.asian_handicap_for(P), scores=M.top_scores(P), n_recent=n,
        factor=min(1.0, factor * rest_mult * agree_mult), agree=agree_label, flags=flags,
        appeal=model.rating(r.home) + model.rating(r.away), odds=odds,
    ))

shown = sorted(preds, key=lambda p: p["time"])
for p in shown:
    p["top"] = False
for p in sorted(shown, key=lambda p: -p["appeal"])[:3]:
    p["top"] = True


def league(p_or_comp) -> str:
    comp = p_or_comp["comp"] if isinstance(p_or_comp, dict) else p_or_comp
    return ALL.get(comp, comp)


def name(p, label):
    return M.pretty(label, p["home"], p["away"])


# safest picks (one per match)
picks = []
for p in shown:
    b = M.best_pick(p["markets"], 0.93 if hide_short else 1.0)
    if b:
        conf = min(0.99, b[2] * p["factor"])
        picks.append(dict(p=p, label=b[1], pick_pretty=name(p, b[1]), prob=b[2], conf=conf, tier=M.tier(conf)))
picks.sort(key=lambda c: -c["conf"])
if not use_demo and picks:
    db.log_predictions(picks[:10])
visible_picks = [c for c in picks if c["conf"] * 100 >= min_conf]

# slips
elig = [p for p in shown if (not strict) or (p["factor"] >= 0.80 and p["n_recent"] >= 10 and p["agree"] != "Split")]
idx_of = {p["key"]: i for i, p in enumerate(elig)}
for k in ("slip_lock", "slip_ban"):
    ss.setdefault(k, {int(t): set() for t in TARGETS})
locked = {t: {(idx_of[k], l) for k, l in v if k in idx_of} for t, v in ss.slip_lock.items()}
banned = {t: {(idx_of[k], l) for k, l in v if k in idx_of} for t, v in ss.slip_ban.items()}
tickets = M.build_odds_tickets(elig, TARGETS, PRICE_MODES[price_label], locked, banned)

# what we recommend per match (for the live tab)
picks_map: dict[tuple, list] = {}
for c in visible_picks[:12]:
    picks_map.setdefault((c["p"]["comp"], c["p"]["home"], c["p"]["away"]), []).append((c["pick_pretty"], c["label"]))
for tk in tickets:
    for leg in tk["legs"]:
        picks_map.setdefault((leg["comp"], leg["home"], leg["away"]), []).append(
            (f'{leg["pick_pretty"]} ({tk["target"]}x slip)', leg["label"]))


# ------------------------------------------------------------------ live panel (auto-refreshing)
def live_panel(compact: bool = False):
    comps = tuple(sorted(fx.comp.unique())) if len(fx) else ()
    if use_demo or not comps:
        if not compact:
            ui.note("Live scores are not available in demo mode." if use_demo
                    else "No matches are scheduled on this date for the selected competitions.")
        return
    b0, b1 = live.window(day)
    rows, notes = live.load_board(comps, b0, b1)
    rows = [r for r in rows if r["date"].tz_convert(TZ).date() == day]
    using_fallback = False
    if not rows and len(fx):
        rows = _fallback_board_from_fx(fx)
        using_fallback = True
    pins = set(ss.get("pins", []))
    rows.sort(key=lambda r: (f'{r["home"]} v {r["away"]}' not in pins, r["league"], r["date"]))
    live_rows = [r for r in rows if r["status"] == "IN_PLAY"]
    if compact:
        if live_rows:
            st.markdown(ui.live_strip(live_rows[:12]), unsafe_allow_html=True)
        return

    now = pd.Timestamp.now(tz=TZ)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Live now", len(live_rows))
    c2.metric("Upcoming", sum(r["status"] == "TIMED" for r in rows))
    c3.metric("Finished", sum(r["status"] == "FINISHED" for r in rows))
    c4.metric("Updated", f"{now:%H:%M:%S}", help=f"Refreshes every {refresh_s}s while this tab is open")
    if using_fallback:
        st.caption("Showing stored fixture schedule (live providers returned no rows for this date).")
    for n_ in notes[:4]:
        st.caption(f"Live feed: {n_}")
    only_pins = st.toggle("Only followed matches", value=False) if pins else False
    for title, status in (("Live now", "IN_PLAY"), ("Finished today", "FINISHED"), ("Coming up", "TIMED")):
        part = [r for r in rows if r["status"] == status and (not only_pins or f'{r["home"]} v {r["away"]}' in pins)]
        if not part:
            continue
        st.markdown(f"#### {title}")
        cols = st.columns(2)
        for i, m in enumerate(part):
            mine = [(t, live.pick_state(lbl, m["hg"], m["ag"], m["status"]))
                    for t, lbl in picks_map.get((m["comp"], m["home"], m["away"]), [])]
            cols[i % 2].markdown(ui.live_card(m, mine[:4]), unsafe_allow_html=True)
    if not rows:
        ui.note("Live providers returned nothing for this date. Check the System tab for provider status.")


def live_strip_panel():
    live_panel(compact=True)


live_fragment = st.fragment(live_panel, run_every=refresh_s)
strip_fragment = st.fragment(live_strip_panel, run_every=refresh_s)

# ------------------------------------------------------------------ page
n_live = sum(1 for r in board_rows if r["status"] == "IN_PLAY" and r["date"].tz_convert(TZ).date() == day)
ui.hero("Football Predictor", f"{day:%A %d %B}",
        f"{len(shown)} matches · {n_live} live now<br>Data: {', '.join(sources)} · {db.db_backend_label()}")
if use_demo:
    st.info("Demo mode: matches and results are synthetic. Untick Demo mode in the sidebar for real data.")

home_tab, live_tab, match_tab, track_tab, status_tab = st.tabs(
    ["Home", "Live", "Matches", "Accuracy", "System"])

# ---------------------------------------------------------------- HOME
with home_tab:
    if not shown:
        ui.note("No predictable matches on this date for the selected competitions. Pick another date or add "
                "competitions in the sidebar." + (f" ({skipped} skipped: not enough history yet.)" if skipped else ""))
    else:
        strip_fragment()
        st.markdown("### Safest picks")
        st.caption("One pick per match: the most likely outcome across every market, with confidence reduced "
                   "when data is thin, a team is tired, or the two models disagree.")
        if not visible_picks:
            ui.note("No picks reach the minimum confidence. Lower it in the sidebar.")
        else:
            cols = st.columns(3)
            for i, c in enumerate(visible_picks[:9]):
                st_ = (board_by_key.get((c["p"]["comp"], c["p"]["home"], c["p"]["away"])) or {}).get("status")
                cols[i % 3].markdown(ui.pick_card(c, league(c["p"]), st_), unsafe_allow_html=True)
            if len(visible_picks) > 9:
                st.caption(f"{len(visible_picks) - 9} more picks are on the Matches tab.")

        st.markdown("### Daily slips: 2x · 5x · 10x")
        st.caption("Total odds fix the win chance: a 2x slip wins about 1 time in 2, a 5x about 1 in 5 and a 10x "
                   "about 1 in 10. The model cannot make them safe, it only picks the best-supported legs. "
                   "Lock a leg to keep it, or swap it for the next best.")

        def _lock(t, key, label):
            ss.slip_lock[t] ^= {(key, label)}

        def _ban(t, key, label):
            ss.slip_ban[t].add((key, label))
            ss.slip_lock[t].discard((key, label))

        def _reset(t):
            ss.slip_lock[t].clear()
            ss.slip_ban[t].clear()

        for col, tk in zip(st.columns(3), tickets):
            with col:
                t = tk["target"]
                if not tk["ok"]:
                    st.markdown(f'<div class="card"><div class="slip-x">{t}<small>x slip</small></div>'
                                f'<div class="sub" style="margin-top:.5rem">{tk["reason"]}</div></div>',
                                unsafe_allow_html=True)
                    if ss.slip_ban[t] or ss.slip_lock[t]:
                        st.button("Reset this slip", key=f"reset{t}", on_click=_reset, args=(t,))
                    continue
                st.markdown(ui.slip_head(tk), unsafe_allow_html=True)
                with st.container(border=True):
                    lines = []
                    for i, leg in enumerate(tk["legs"]):
                        key = elig[leg["match_idx"]]["key"]
                        b = board_by_key.get((leg["comp"], leg["home"], leg["away"]))
                        state = live.pick_state(leg["label"], b["hg"], b["ag"], b["status"]) if b else None
                        state = state if state not in (None, "pending") else None
                        lines.append(f'{leg["home"]} v {leg["away"]}: {leg["pick_pretty"]} @{leg["odds"]:.2f}')
                        a_, b_, c_ = st.columns([8, 1, 1])
                        a_.markdown(ui.leg_row(leg, league(leg["comp"]), state), unsafe_allow_html=True)
                        is_locked = (key, leg["label"]) in ss.slip_lock[t]
                        b_.button("", icon=":material/lock:" if is_locked else ":material/lock_open:",
                                  key=f"lock{t}_{i}", on_click=_lock, args=(t, key, leg["label"]),
                                  help="Locked: kept when the slip is rebuilt" if is_locked else "Click to keep this leg")
                        c_.button("", icon=":material/swap_horiz:", key=f"ban{t}_{i}", on_click=_ban,
                                  args=(t, key, leg["label"]), help="Swap this leg for the next best")
                    if ss.slip_ban[t] or ss.slip_lock[t]:
                        st.button("Reset this slip", key=f"reset{t}", on_click=_reset, args=(t,))
                    st.code("\n".join(lines + [f"Total odds {tk['total_odds']:.2f}"]), language=None)

        st.markdown("### Value picks")
        rows = []
        for p in shown:
            for g, l, pr in p["markets"]:
                o = p["odds"].get(l)
                if o and pr >= 0.30 and pr * o - 1 >= 0.05 and g not in M.NOT_PICKS:
                    rows.append({"Match": f"{p['home']} v {p['away']}", "League": league(p), "Pick": name(p, l),
                                 "Model": pr * 100, "Best price": o, "Edge": (pr * o - 1) * 100})
        if not any(p["odds"] for p in shown):
            ui.note("No bookmaker prices found for these matches yet. ESPN provides prices for many leagues; "
                    "add ODDS_API_KEY for more.")
        elif rows:
            st.dataframe(pd.DataFrame(rows).sort_values("Edge", ascending=False).head(8), hide_index=True,
                         width="stretch", column_config={
                             "Model": st.column_config.NumberColumn(format="%.0f%%"),
                             "Edge": st.column_config.NumberColumn(format="%+.0f%%")})
            st.caption("Edge = model probability x price - 1. A very large edge usually means the model is missing "
                       "something (injuries, lineups, motivation), so treat anything above 15% with suspicion.")
        else:
            ui.note("No clear value against the current prices.")
        if skipped:
            st.caption(f"{skipped} match(es) skipped because a team has too little stored history.")

# ---------------------------------------------------------------- LIVE
with live_tab:
    st.markdown("### Live games")
    ss.setdefault("pins", [])
    options = [f'{p["home"]} v {p["away"]}' for p in shown]
    st.multiselect("Follow matches (they stay on top)", options, key="pins", placeholder="Choose matches to follow")
    live_fragment()

# ---------------------------------------------------------------- MATCHES
with match_tab:
    if not shown:
        ui.note("No matches to list for this date and selection.")
    else:
        f1, f2 = st.columns([3, 2])
        q = f1.text_input("Search", placeholder="Team or league, e.g. Arsenal or MLS", label_visibility="collapsed")
        sort_by = f2.segmented_control("Sort", ["Time", "Confidence", "Appeal"], default="Time",
                                       label_visibility="collapsed")
        best = {c["p"]["key"]: c for c in picks}
        view = [p for p in shown if q.strip().lower() in f'{p["home"]} {p["away"]} {league(p)}'.lower()]
        if sort_by == "Confidence":
            view.sort(key=lambda p: -(best[p["key"]]["conf"] if p["key"] in best else 0))
        elif sort_by == "Appeal":
            view.sort(key=lambda p: -p["appeal"])
        if not view:
            ui.note("Nothing matches that search.")
        else:
            table = []
            for p in view:
                pm = {l: pr for _, l, pr in p["markets"]}
                c = best.get(p["key"])
                table.append({
                    "": "⭐" if p["top"] else "", "Time": p["time"], "League": league(p),
                    "Match": f"{p['home']} v {p['away']}",
                    "Home": pm["Home win"] * 100, "Draw": pm["Draw"] * 100, "Away": pm["Away win"] * 100,
                    "Over 2.5": pm["Over 2.5 goals"] * 100, "BTTS": pm["BTTS Yes"] * 100,
                    "Top pick": f'{c["pick_pretty"]} ({c["prob"]:.0%})' if c else "",
                })
            pc = {k: st.column_config.NumberColumn(format="%.0f%%") for k in ("Home", "Draw", "Away", "Over 2.5", "BTTS")}
            event = st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch", column_config=pc,
                                 on_select="rerun", selection_mode="single-row", key="match_table")
            st.caption("Click a row to open every market for that match. ⭐ = the three most appealing matches.")
            rows_sel = event.selection.rows if event and event.selection else []
            if rows_sel:
                p = view[rows_sel[0]]
                st.markdown(f"### {p['home']} v {p['away']}")
                st.markdown(
                    ui.chip(league(p)) + ui.chip(f"xG {p['lh']:.2f} - {p['la']:.2f}", "lower") + ui.agree_chip(p["agree"])
                    + "".join(ui.chip(f, "warn") for f in p["flags"]), unsafe_allow_html=True)

                def table_for(groups):
                    out = []
                    for g, l, pr in p["markets"]:
                        if g in groups:
                            o = p["odds"].get(l)
                            out.append({"Market": name(p, l), "Probability": pr * 100,
                                        "Fair odds": round(1 / pr, 2) if pr > 0.001 else None,
                                        "Best price": o, "Edge": (pr * o - 1) * 100 if o else None})
                    t = pd.DataFrame(out)
                    if t["Best price"].isna().all():
                        t = t.drop(columns=["Best price", "Edge"])
                    st.dataframe(t, hide_index=True, width="stretch", column_config={
                        "Probability": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
                        "Edge": st.column_config.NumberColumn(format="%+.0f%%")})

                t1, t2, t3, t4, t5 = st.tabs(["Result", "Goals", "Asian handicap", "Clean sheets", "Correct score"])
                with t1:
                    table_for(["Result", "Double chance", "Draw no bet"])
                with t2:
                    table_for(["Total goals", "BTTS", "Team goals", "Goal ranges"])
                with t3:
                    ah = pd.DataFrame([{
                        "Line": name(p, a["label"]), "Fair cover": a["fair_prob"] * 100, "Win": a["win"] * 100,
                        "Half win": a["half_win"] * 100, "Refund": a["push"] * 100,
                        "Fair odds": round(1 / a["fair_prob"], 2) if a["fair_prob"] > 0.01 else None} for a in p["ah"]])
                    st.dataframe(ah, hide_index=True, width="stretch", column_config={
                        "Fair cover": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
                        "Win": st.column_config.NumberColumn(format="%.0f%%"),
                        "Half win": st.column_config.NumberColumn(format="%.0f%%"),
                        "Refund": st.column_config.NumberColumn(format="%.0f%%")})
                with t4:
                    table_for(["Handicap", "Clean sheet"])
                with t5:
                    cs = pd.DataFrame([(s, pr * 100) for s, pr in p["scores"]], columns=["Score (home-away)", "Probability"])
                    st.dataframe(cs, hide_index=True, width="stretch", column_config={
                        "Probability": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=25)})
        st.caption("Model probabilities, not guarantees. Never stake money you can't afford to lose.")

# ---------------------------------------------------------------- ACCURACY
with track_tab:
    st.markdown("### Logged picks")
    hist = db.load_prediction_history(limit=200)
    if hist.empty:
        ui.note("No live predictions logged yet. Picks are saved each time you open a matchday in live mode and "
                "graded automatically when the matches finish.")
    else:
        settled = hist[hist["outcome"] != "pending"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total logged", len(hist))
        m2.metric("Settled", len(settled))
        if not settled.empty:
            wins = settled["outcome"].isin(["won", "half_win"]).sum()
            non_push = settled[settled["outcome"] != "push"]
            safest = non_push[non_push["tier"] == "Safest"]
            m3.metric("Overall hit rate", ui.pct(wins / len(non_push)) if len(non_push) else "–")
            m4.metric("Safest-tier hit rate",
                      ui.pct(safest["outcome"].isin(["won", "half_win"]).sum() / len(safest)) if len(safest) else "–")
        st.dataframe(hist[["match_date", "comp", "home", "away", "pick_label", "prob", "conf", "tier", "outcome"]],
                     hide_index=True, width="stretch", column_config={
                         "prob": st.column_config.NumberColumn("Prob", format="%.2f"),
                         "conf": st.column_config.NumberColumn("Conf", format="%.2f")})
    st.divider()
    st.markdown("### Historical check")
    st.caption("Refits the model on older data, predicts the most recent matches, and compares the probabilities "
               "with what really happened.")
    days = st.slider("Days to test", 30, 120, 60)
    if st.button("Run model check"):
        with st.spinner("Testing..."):
            res = run_check(df, days)
        if not res:
            st.info("Not enough finished matches in that window.")
        else:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Matches tested", res["n"])
            c2.metric("Result right", ui.pct(res["acc_1x2"]))
            c3.metric("Over/Under 2.5 right", ui.pct(res["acc_o25"]))
            c4.metric("BTTS right", ui.pct(res["acc_btts"]))
            calib = res["calib"].rename(columns={"Avg_probability": "Model said", "Actually_won": "Actually won"})
            calib["Model said"] *= 100
            calib["Actually won"] *= 100
            st.dataframe(calib, hide_index=True, width="stretch", column_config={
                "Model said": st.column_config.NumberColumn(format="%.0f%%"),
                "Actually won": st.column_config.NumberColumn(format="%.0f%%")})

# ---------------------------------------------------------------- SYSTEM
with status_tab:
    s1, s2, s3 = st.columns(3)
    s1.metric("Database", db.db_backend_label())
    s2.metric("Stored matches", len(df))
    age = db.last_sync_age_hours()
    s3.metric("Last sync", f"{age:.1f}h ago" if age is not None else "Not synced yet")

    st.markdown("### Live score providers")
    live_sources = {r["id"].split("-", 1)[0] for r in board_rows if isinstance(r.get("id"), str)}
    st.dataframe(pd.DataFrame([
        {
            "Provider": "ESPN",
            "Configured": "Enabled (no key)",
            "Status": "Returned matches" if "espn" in live_sources else "No rows / blocked on current query",
        },
        {
            "Provider": "API-Football",
            "Configured": "Key set" if apifb_key else "Missing API_FOOTBALL_KEY",
            "Status": "Returned matches" if "apifb" in live_sources else ("Standby / 0 rows" if apifb_key else "Disabled"),
        },
        {
            "Provider": "FotMob",
            "Configured": "Enabled" if fotmob_enabled else "Disabled (ENABLE_FOTMOB=0)",
            "Status": "Returned matches" if "fotmob" in live_sources else ("Standby / blocked" if fotmob_enabled else "Disabled"),
        },
        {
            "Provider": "Sofascore",
            "Configured": "Enabled" if sofascore_enabled else "Disabled (ENABLE_SOFASCORE=0)",
            "Status": "Returned matches" if "sofa" in live_sources else ("Standby / blocked" if sofascore_enabled else "Disabled"),
        },
    ]), hide_index=True, width="stretch")

    st.markdown("### Competition coverage")
    cov = db.coverage_by_comp()
    group_of = {c: g for g, d in SCOPES.items() for c in d}
    st.dataframe(pd.DataFrame([{
        "Group": group_of.get(c, ""), "Competition": n, "Finished stored": cov.get(c, {}).get("finished", 0),
        "Newest result": str(cov.get(c, {}).get("last_finished") or "")[:10],
        "Upcoming": cov.get(c, {}).get("upcoming", 0),
        "Status": "OK" if cov.get(c, {}).get("finished", 0) >= 40 else ("Thin" if cov.get(c) else "No data")}
        for c, n in ALL.items()]), hide_index=True, width="stretch")
    st.caption("'No data' for a World league usually means ESPN does not serve that league code (or the "
               "league is out of season). Add or fix codes with EXTRA_ESPN_LEAGUES.")
    st.markdown("### Keys")
    st.write({
        "DATABASE_URL (Neon)": bool(os.environ.get("DATABASE_URL", "").strip()),
        "FOOTBALL_DATA_KEY": bool(fd_key),
        "HIGHLIGHTLY_KEY": bool(high_key),
        "API_FOOTBALL_KEY": bool(apifb_key),
        "ESPN (no key needed)": "enabled",
        "FotMob (public feed)": "enabled" if fotmob_enabled else "disabled",
        "Sofascore (public feed)": "enabled" if sofascore_enabled else "disabled",
        "ODDS_API_KEY": bool(okey),
        "APP_PASSWORD": bool(os.environ.get("APP_PASSWORD", "").strip()),
    })
    states = db.list_provider_states()
    if states:
        st.markdown("### Provider circuit breakers")
        st.dataframe(pd.DataFrame(states), hide_index=True, width="stretch")
    if board_notes:
        st.markdown("### Live feed notes")
        for n_ in board_notes:
            st.caption(f"Live feed: {n_}")
