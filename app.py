import hmac
import os

from dotenv import load_dotenv
import pandas as pd
import streamlit as st

import db
<<<<<<< HEAD
import live
import model as M
import ui
from config import ALL, EUROPE, OTHERS, TOP5, TZ, WORLD
=======
import model as M
from config import ALL, EUROPE, OTHERS, TOP5, TZ
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
from data import load_matches
from demo import demo_data
from odds import load_odds, match_prices

load_dotenv()
<<<<<<< HEAD
st.set_page_config(page_title="Football Predictor", page_icon="⚽", layout="wide")
ui.inject_css()

DONE = ["FINISHED", "POSTPONED", "CANCELLED", "SUSPENDED", "AWARDED"]
SCOPES = {"Europe": EUROPE, "Top 5": TOP5, "Other top leagues": OTHERS, "World": WORLD}
TARGETS = (2.0, 5.0, 10.0)
PRICE_MODES = {"Auto (real prices first)": "auto", "Bookmaker prices only": "real", "Allow model fair odds": "any"}
ss = st.session_state
=======

st.set_page_config(page_title="Football Predictor", page_icon="⚽", layout="wide")

DONE = ["FINISHED", "POSTPONED", "CANCELLED", "SUSPENDED", "AWARDED"]

# ------------------------------------------------------------------ responsive styling
st.markdown("""
<style>
.block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1280px; }
.badge {
    display: inline-block; padding: 2px 10px; border-radius: 999px;
    font-size: 0.78rem; font-weight: 600; margin-right: 6px;
}
.badge-safest { background: #D7F5E3; color: #115E34; }
.badge-solid { background: #FEF3C7; color: #92400E; }
.badge-lower { background: #E5E7EB; color: #374151; }
.badge-agree { background: #DBEAFE; color: #1E40AF; }
.badge-split { background: #FEE2E2; color: #991B1B; }
.pick-sub { color: #4B5563; font-size: 0.88rem; margin-top: 2px; }
@media (max-width: 768px) {
    .block-container { padding-left: 0.8rem; padding-right: 0.8rem; }
}
</style>
""", unsafe_allow_html=True)
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7


# ------------------------------------------------------------------ access
def gate():
    pw = os.environ.get("APP_PASSWORD", "")
<<<<<<< HEAD
    if not pw or ss.get("ok"):
        return
    ui.hero("Private", "Football Predictor", "Enter the password to continue")
    entered = st.text_input("Password", type="password")
    if entered and hmac.compare_digest(entered, pw):
        ss.ok = True
=======
    if not pw or st.session_state.get("ok"):
        return
    st.title("Football Predictor")
    entered = st.text_input("Password", type="password")
    if entered and hmac.compare_digest(entered, pw):
        st.session_state.ok = True
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
        st.rerun()
    if entered:
        st.error("Wrong password.")
    st.stop()


gate()


<<<<<<< HEAD
# ------------------------------------------------------------------ cached work
=======
# ------------------------------------------------------------------ data & model
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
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
<<<<<<< HEAD
okey = os.environ.get("ODDS_API_KEY", "").strip()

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
=======
demo = os.environ.get("DEMO_MODE") == "1"

# ------------------------------------------------------------------ sidebar
st.sidebar.header("Settings")
day = st.sidebar.date_input("Date", value=pd.Timestamp.now(tz=TZ).date())
n_extra = st.sidebar.slider("Extra top matches from other leagues", 0, 10, 3)
hide_short = st.sidebar.checkbox(
    "Hide near-certain picks (over 93%)",
    value=True,
    help="Markets like Over 0.5 goals almost always win, but bookmakers pay almost nothing on them.",
)
use_demo_toggle = st.sidebar.checkbox("Demo mode (synthetic data)", value=demo)
force_sync = st.sidebar.button("Refresh live data now", use_container_width=True)

with st.spinner("Loading match data & fitting model..."):
    try:
        if use_demo_toggle:
            df, warns, sources = load_demo()
        else:
            df, warns, sources = load_matches(
                fd_key=fd_key,
                high_key=high_key,
                force_refresh=force_sync,
            )
    except Exception as e:
        st.error(f"Could not load live match data: {e}")
        st.info("Tip: toggle 'Demo mode' in the sidebar to test the app offline.")
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
        st.stop()
    model = fit_model(df)

if warns:
<<<<<<< HEAD
    with st.sidebar.expander(f"Provider notes ({len(warns)})"):
        for w in warns:
            st.caption(w)
=======
    st.sidebar.warning("Provider notes:\n\n" + "\n".join(f"- {w}" for w in warns))
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7

# ------------------------------------------------------------------ predictions
df = df.copy()
df["local"] = df.date.dt.tz_convert(TZ)
<<<<<<< HEAD
allowed = set().union(*[set(SCOPES[s]) for s in scopes]) if scopes else set()
fx = df[(~df.status.isin(DONE)) & (df.local.dt.date == day) & (df.comp.isin(allowed))].sort_values("date")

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
=======
fx = df[(~df.status.isin(DONE)) & (df.local.dt.date == day)].sort_values("date")

events = []
okey = os.environ.get("ODDS_API_KEY", "").strip()
if okey and not use_demo_toggle and len(fx):
    events, owarns = load_odds(okey, tuple(sorted(fx.comp.unique())))
    if owarns:
        st.sidebar.warning("\n".join(owarns))
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7

preds, skipped = [], 0
for r in fx.itertuples():
    if not (model.knows(r.home) and model.knows(r.away)):
        skipped += 1
        continue
    lh, la = model.lambdas(r.home, r.away)
    P = M.score_matrix(lh, la)
    markets = M.markets_for(P)
<<<<<<< HEAD
=======
    ah_rows = M.asian_handicap_for(P)
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
    factor, n = M.data_factor(model, r.home, r.away)
    agree_mult, agree_label = M.model_agreement(model, r.home, r.away, markets)
    flags = []
    if n < 8:
        flags.append("limited recent data")
    for t in (r.home, r.away):
        if M.short_rest(model, t, r.date):
            flags.append(f"{t} played in the last 3 days")
    rest_mult = 0.97 if any("played" in f for f in flags) else 1.0
<<<<<<< HEAD
    espn_p = (board_by_key.get((r.comp, r.home, r.away)) or {}).get("prices", {})
    api_p = match_prices(events, (r.home, r.home_full), (r.away, r.away_full), r.date) if events else {}
    odds = {k: max(espn_p.get(k, 0), api_p.get(k, 0)) for k in set(espn_p) | set(api_p)}
    preds.append(dict(
        key=f"{r.comp}|{r.home}|{r.away}", comp=r.comp, home=r.home, away=r.away,
        date_utc=r.date, time=r.local.strftime("%H:%M"), lh=lh, la=la, markets=markets,
        ah=M.asian_handicap_for(P), scores=M.top_scores(P), n_recent=n,
        factor=min(1.0, factor * rest_mult * agree_mult), agree=agree_label, flags=flags,
        appeal=model.rating(r.home) + model.rating(r.away), odds=odds,
    ))

shown = sorted(preds, key=lambda p: p["time"])
=======
    total_factor = min(1.0, factor * rest_mult * agree_mult)
    preds.append(dict(
        comp=r.comp,
        home=r.home,
        away=r.away,
        date_utc=r.date,
        time=r.local.strftime("%H:%M"),
        lh=lh,
        la=la,
        markets=markets,
        ah=ah_rows,
        scores=M.top_scores(P),
        factor=total_factor,
        agree=agree_label,
        flags=flags,
        appeal=model.rating(r.home) + model.rating(r.away),
        odds=match_prices(events, (r.home, r.home_full), (r.away, r.away_full), r.date) if events else {},
    ))

main = [p for p in preds if p["comp"] not in OTHERS]
extras = sorted((p for p in preds if p["comp"] in OTHERS), key=lambda p: -p["appeal"])[:n_extra]
shown = sorted(main + extras, key=lambda p: p["time"])
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
for p in shown:
    p["top"] = False
for p in sorted(shown, key=lambda p: -p["appeal"])[:3]:
    p["top"] = True


<<<<<<< HEAD
def league(p_or_comp) -> str:
    comp = p_or_comp["comp"] if isinstance(p_or_comp, dict) else p_or_comp
    return ALL.get(comp, comp)


=======
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
def name(p, label):
    return M.pretty(label, p["home"], p["away"])


<<<<<<< HEAD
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
    for n_ in notes[:3]:
        st.caption(f"ESPN: {n_}")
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
        ui.note("ESPN returned nothing for this date. It may be blocking this connection; see the System tab.")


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
=======
def pct(x):
    return f"{x:.0%}"


def _badge_html(t_label, agree_label):
    t_cls = "badge-safest" if t_label == "Safest" else ("badge-solid" if t_label == "Solid" else "badge-lower")
    a_cls = "badge-split" if agree_label == "Split" else "badge-agree"
    return (
        f'<span class="badge {t_cls}">{t_label}</span>'
        f'<span class="badge {a_cls}">Agreement: {agree_label}</span>'
    )


# ------------------------------------------------------------------ pages
today_tab, track_tab, status_tab = st.tabs(["Matches & Safe Picks", "Accuracy Tracker", "System & API Status"])

with today_tab:
    st.title("Football Predictions")
    st.caption(
        f"{day:%A %d %B %Y}  ·  times in Lagos  ·  "
        f"Data: {', '.join(sources)}  ·  Storage: {db.db_backend_label()}"
    )
    if use_demo_toggle:
        st.info("Demo mode active: matches and results are synthetic. Disable Demo mode in the sidebar for live ESPN / football-data.org fixtures.")
    if skipped:
        st.caption(f"{skipped} match(es) skipped because a team has no recent finished results in the stored history.")
    if not shown:
        st.info("No matches from the covered competitions on this date. Pick another date in the sidebar.")
        st.stop()

    # ---- safest picks (home screen)
    picks = []
    for p in shown:
        b = M.best_pick(p["markets"], 0.93 if hide_short else 1.0)
        if b:
            conf = min(0.99, b[2] * p["factor"])
            picks.append(dict(
                p=p,
                label=b[1],
                pick_pretty=name(p, b[1]),
                prob=b[2],
                conf=conf,
                tier=M.tier(conf),
            ))
    picks.sort(key=lambda c: -c["conf"])

    if not use_demo_toggle and picks:
        db.log_predictions(picks[:10])

    st.subheader("AI Safest Picks Today")
    f1, f2, f3 = st.columns([2, 2, 2])
    group_filter = f1.selectbox("Competition group", ["All", "European", "Top 5 Leagues", "Others"])
    min_conf = f2.slider("Minimum confidence %", 50, 90, 65, step=5)
    max_cards = f3.selectbox("Picks to show", [5, 8, 12], index=0)

    filtered_picks = []
    for c in picks:
        comp = c["p"]["comp"]
        if group_filter == "European" and comp not in EUROPE:
            continue
        if group_filter == "Top 5 Leagues" and comp not in TOP5:
            continue
        if group_filter == "Others" and comp not in OTHERS:
            continue
        if c["conf"] * 100 < min_conf:
            continue
        filtered_picks.append(c)

    if not filtered_picks:
        st.info("No picks match the current filter. Lower the minimum confidence or switch competition group.")
    else:
        for c in filtered_picks[:max_cards]:
            p = c["p"]
            with st.container(border=True):
                col_a, col_b, col_c, col_d = st.columns([4, 4, 2, 3])
                col_a.markdown(
                    f"**{p['home']} vs {p['away']}**  \n"
                    f"<span class='pick-sub'>{ALL.get(p['comp'], p['comp'])} · {p['time']}</span>",
                    unsafe_allow_html=True,
                )
                col_b.markdown(f"### {c['pick_pretty']}")
                col_c.metric("Probability", pct(c["prob"]), help=f"Fair odds {1 / c['prob']:.2f}")
                price = p["odds"].get(c["label"])
                col_d.markdown(
                    _badge_html(c["tier"], p["agree"])
                    + f"<br>Confidence: **{pct(c['conf'])}**"
                    + (f"<br>Best odds: **{price:.2f}**" if price else "")
                    + (f"<br><span class='pick-sub'>{'; '.join(p['flags'])}</span>" if p["flags"] else ""),
                    unsafe_allow_html=True,
                )

    # ---- daily 2 / 5 / 10 odds picks
    st.subheader("Daily Recommended Odds Tickets (2x · 5x · 10x)")
    st.caption(
        "Built from today's highest-confidence picks (max 1 leg per match). "
        "Uses live bookmaker odds when ODDS_API_KEY is active, otherwise model fair odds."
    )
    tickets = M.build_odds_tickets(shown, targets=(2.0, 5.0, 10.0))
    if not tickets:
        st.info("Not enough eligible matches today to build 2x / 5x / 10x tickets.")
    else:
        t_cols = st.columns(len(tickets))
        icons = {2: "🎯", 5: "🔥", 10: "🚀"}
        for col, tk in zip(t_cols, tickets):
            with col:
                with st.container(border=True):
                    st.markdown(f"### {icons.get(tk['target'], '🎟️')} {tk['target']} Odds Pick")
                    m1, m2 = st.columns(2)
                    m1.metric("Total Odds", f"{tk['total_odds']:.2f}")
                    m2.metric("Win Chance", pct(tk["joint_prob"]))
                    for idx_l, leg in enumerate(tk["legs"], 1):
                        st.markdown(
                            f"**{idx_l}. {leg['home']} vs {leg['away']}**  \n"
                            f"{leg['pick_pretty']} · **@{leg['odds']:.2f}** "
                            f"({leg['odds_source']}, {pct(leg['prob'])})"
                        )

    # ---- value picks
    st.subheader("Value Picks")
    if not events:
        st.caption("Add `ODDS_API_KEY` (free from the-odds-api.com) to compare model probabilities against live bookmaker prices.")
    else:
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
        rows = []
        for p in shown:
            for g, l, pr in p["markets"]:
                o = p["odds"].get(l)
<<<<<<< HEAD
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
=======
                if o and pr >= 0.30 and pr * o - 1 >= 0.05:
                    rows.append({
                        "Match": f"{p['home']} vs {p['away']}",
                        "Pick": name(p, l),
                        "Model": pr * 100,
                        "Best odds": o,
                        "Edge": (pr * o - 1) * 100,
                    })
        if rows:
            vdf = pd.DataFrame(rows).sort_values("Edge", ascending=False).head(6)
            st.dataframe(vdf, hide_index=True, use_container_width=True, column_config={
                "Model": st.column_config.NumberColumn(format="%.0f%%"),
                "Edge": st.column_config.NumberColumn(format="%+.0f%%"),
            })
        else:
            st.caption("No clear value found against the bookmakers' best prices.")

    # ---- matches by competition
    def section(title, comps):
        items = [p for p in shown if p["comp"] in comps]
        if not items:
            return
        st.subheader(title)
        rows = []
        for p in items:
            pm = {l: pr for _, l, pr in p["markets"]}
            rows.append({
                "Time": p["time"],
                "League": ALL.get(p["comp"], p["comp"]),
                "Match": ("⭐ " if p["top"] else "") + f"{p['home']} vs {p['away']}",
                "Home": pm["Home win"] * 100,
                "Draw": pm["Draw"] * 100,
                "Away": pm["Away win"] * 100,
                "Over 2.5": pm["Over 2.5 goals"] * 100,
                "BTTS": pm["BTTS Yes"] * 100,
                "Exp. goals": round(p["lh"] + p["la"], 1),
            })
        pc = {k: st.column_config.NumberColumn(format="%.0f%%") for k in ("Home", "Draw", "Away", "Over 2.5", "BTTS")}
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True, column_config=pc)

    section("European Competitions", EUROPE)
    section("Top Five Leagues", TOP5)
    section("Other Top Matches", OTHERS)
    st.caption("⭐ = top three highest-rated matches of the day.")

    # ---- full detail for one match
    st.subheader("All Markets for a Match")
    i = st.selectbox(
        "Select match",
        range(len(shown)),
        format_func=lambda k: f"{shown[k]['time']}  {shown[k]['home']} vs {shown[k]['away']} ({ALL.get(shown[k]['comp'], shown[k]['comp'])})",
    )
    p = shown[i]
    st.caption(
        f"Expected goals: {p['home']} {p['lh']:.2f} - {p['la']:.2f} {p['away']}  ·  "
        f"Model agreement: {p['agree']}"
        + (f"  ·  {'; '.join(p['flags'])}" if p["flags"] else "")
    )

    def table(groups):
        rows = []
        for g, l, pr in p["markets"]:
            if g in groups:
                o = p["odds"].get(l)
                rows.append({
                    "Market": name(p, l),
                    "Probability": pr * 100,
                    "Fair odds": round(1 / pr, 2) if pr > 0.001 else None,
                    "Best odds": o,
                    "Edge": (pr * o - 1) * 100 if o else None,
                })
        t = pd.DataFrame(rows)
        if t["Best odds"].isna().all():
            t = t.drop(columns=["Best odds", "Edge"])
        cfg = {
            "Probability": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
            "Edge": st.column_config.NumberColumn(format="%+.0f%%"),
        }
        st.dataframe(t, hide_index=True, use_container_width=True, column_config=cfg)

    t1, t2, t3, t4, t5 = st.tabs(["Result", "Goals", "Asian Handicap", "Clean Sheets & European HC", "Correct Score"])
    with t1:
        table(["Result", "Double chance", "Draw no bet"])
    with t2:
        table(["Total goals", "BTTS", "Team goals", "Goal ranges"])
    with t3:
        ah_df = pd.DataFrame([
            {
                "Line": name(p, a["label"]),
                "Fair Cover %": a["fair_prob"] * 100,
                "Win %": a["win"] * 100,
                "Half-Win %": a["half_win"] * 100,
                "Push (Refund) %": a["push"] * 100,
                "Fair odds": round(1 / a["fair_prob"], 2) if a["fair_prob"] > 0.01 else None,
            }
            for a in p["ah"]
        ])
        st.dataframe(ah_df, hide_index=True, use_container_width=True, column_config={
            "Fair Cover %": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
            "Win %": st.column_config.NumberColumn(format="%.0f%%"),
            "Half-Win %": st.column_config.NumberColumn(format="%.0f%%"),
            "Push (Refund) %": st.column_config.NumberColumn(format="%.0f%%"),
        })
    with t4:
        table(["Handicap", "Clean sheet"])
    with t5:
        cs = pd.DataFrame([(s, pr * 100) for s, pr in p["scores"]], columns=["Score (home-away)", "Probability"])
        st.dataframe(cs, hide_index=True, use_container_width=True, column_config={
            "Probability": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=25),
        })
    st.caption("These are model probabilities, not guarantees. Never stake money you can't afford to lose.")

with track_tab:
    st.subheader("Live Logged Picks Accuracy")
    hist = db.load_prediction_history(limit=200)
    if hist.empty:
        st.info("No live predictions logged yet. Once you run live mode for a matchday, picks are saved here and automatically graded when matches finish.")
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
    else:
        settled = hist[hist["outcome"] != "pending"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total logged", len(hist))
        m2.metric("Settled", len(settled))
        if not settled.empty:
            wins = settled["outcome"].isin(["won", "half_win"]).sum()
            non_push = settled[settled["outcome"] != "push"]
<<<<<<< HEAD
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
=======
            hit_rate = wins / len(non_push) if len(non_push) else 0.0
            safest = non_push[non_push["tier"] == "Safest"]
            safest_rate = (safest["outcome"].isin(["won", "half_win"]).sum() / len(safest)) if len(safest) else 0.0
            m3.metric("Overall hit rate", pct(hit_rate))
            m4.metric("Safest-tier hit rate", pct(safest_rate) if len(safest) else "—")
        else:
            m3.metric("Overall hit rate", "—")
            m4.metric("Safest-tier hit rate", "—")
        st.dataframe(
            hist[["match_date", "comp", "home", "away", "pick_label", "prob", "conf", "tier", "outcome"]],
            hide_index=True,
            use_container_width=True,
            column_config={
                "prob": st.column_config.NumberColumn("Prob", format="%.2f"),
                "conf": st.column_config.NumberColumn("Conf", format="%.2f"),
            },
        )

    st.divider()
    st.subheader("Historical Backtest (Calibration Check)")
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
    days = st.slider("Days to test", 30, 120, 60)
    if st.button("Run model check"):
        with st.spinner("Testing..."):
            res = run_check(df, days)
        if not res:
            st.info("Not enough finished matches in that window.")
        else:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Matches tested", res["n"])
<<<<<<< HEAD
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
        "FOOTBALL_DATA_KEY": bool(fd_key), "HIGHLIGHTLY_KEY": bool(high_key),
        "ESPN (no key needed)": "enabled", "ODDS_API_KEY": bool(okey),
        "APP_PASSWORD": bool(os.environ.get("APP_PASSWORD", "").strip()),
    })
    states = db.list_provider_states()
    if states:
        st.markdown("### Provider circuit breakers")
        st.dataframe(pd.DataFrame(states), hide_index=True, width="stretch")
    for n_ in board_notes:
        st.caption(f"Live feed: {n_}")
=======
            c2.metric("Result right", pct(res["acc_1x2"]))
            c3.metric("Over/Under 2.5 right", pct(res["acc_o25"]))
            c4.metric("BTTS right", pct(res["acc_btts"]))
            calib = res["calib"].rename(columns={"Avg_probability": "Model said", "Actually_won": "Actually won"})
            calib["Model said"] *= 100
            calib["Actually won"] *= 100
            st.dataframe(calib, hide_index=True, use_container_width=True, column_config={
                "Model said": st.column_config.NumberColumn(format="%.0f%%"),
                "Actually won": st.column_config.NumberColumn(format="%.0f%%"),
            })

with status_tab:
    st.subheader("System & API Status")
    s1, s2, s3 = st.columns(3)
    s1.metric("Database Backend", db.db_backend_label())
    s2.metric("Stored Matches", len(df))
    age = db.last_sync_age_hours()
    s3.metric("Last DB Sync", f"{age:.1f}h ago" if age is not None else "Not synced yet")

    st.markdown("**Configured Keys:**")
    st.write({
        "DATABASE_URL (Neon)": bool(os.environ.get("DATABASE_URL", "").strip()),
        "FOOTBALL_DATA_KEY": bool(fd_key),
        "HIGHLIGHTLY_KEY": bool(high_key),
        "ESPN Public Fallback": "Enabled (no key required)",
        "ODDS_API_KEY": bool(okey),
        "APP_PASSWORD": bool(os.environ.get("APP_PASSWORD", "").strip()),
    })

    states = db.list_provider_states()
    if states:
        st.markdown("**Provider Circuit-Breaker States:**")
        st.dataframe(pd.DataFrame(states), hide_index=True, use_container_width=True)
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
