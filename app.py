import hmac
import os

from dotenv import load_dotenv
import pandas as pd
import streamlit as st

import db
import model as M
from config import ALL, EUROPE, OTHERS, TOP5, TZ
from data import load_matches
from demo import demo_data
from odds import load_odds, match_prices

load_dotenv()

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


# ------------------------------------------------------------------ access
def gate():
    pw = os.environ.get("APP_PASSWORD", "")
    if not pw or st.session_state.get("ok"):
        return
    st.title("Football Predictor")
    entered = st.text_input("Password", type="password")
    if entered and hmac.compare_digest(entered, pw):
        st.session_state.ok = True
        st.rerun()
    if entered:
        st.error("Wrong password.")
    st.stop()


gate()


# ------------------------------------------------------------------ data & model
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
        st.stop()
    model = fit_model(df)

if warns:
    st.sidebar.warning("Provider notes:\n\n" + "\n".join(f"- {w}" for w in warns))

# ------------------------------------------------------------------ predictions
df = df.copy()
df["local"] = df.date.dt.tz_convert(TZ)
fx = df[(~df.status.isin(DONE)) & (df.local.dt.date == day)].sort_values("date")

events = []
okey = os.environ.get("ODDS_API_KEY", "").strip()
if okey and not use_demo_toggle and len(fx):
    events, owarns = load_odds(okey, tuple(sorted(fx.comp.unique())))
    if owarns:
        st.sidebar.warning("\n".join(owarns))

preds, skipped = [], 0
for r in fx.itertuples():
    if not (model.knows(r.home) and model.knows(r.away)):
        skipped += 1
        continue
    lh, la = model.lambdas(r.home, r.away)
    P = M.score_matrix(lh, la)
    markets = M.markets_for(P)
    ah_rows = M.asian_handicap_for(P)
    factor, n = M.data_factor(model, r.home, r.away)
    agree_mult, agree_label = M.model_agreement(model, r.home, r.away, markets)
    flags = []
    if n < 8:
        flags.append("limited recent data")
    for t in (r.home, r.away):
        if M.short_rest(model, t, r.date):
            flags.append(f"{t} played in the last 3 days")
    rest_mult = 0.97 if any("played" in f for f in flags) else 1.0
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
for p in shown:
    p["top"] = False
for p in sorted(shown, key=lambda p: -p["appeal"])[:3]:
    p["top"] = True


def name(p, label):
    return M.pretty(label, p["home"], p["away"])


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
        rows = []
        for p in shown:
            for g, l, pr in p["markets"]:
                o = p["odds"].get(l)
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
    else:
        settled = hist[hist["outcome"] != "pending"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total logged", len(hist))
        m2.metric("Settled", len(settled))
        if not settled.empty:
            wins = settled["outcome"].isin(["won", "half_win"]).sum()
            non_push = settled[settled["outcome"] != "push"]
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
    days = st.slider("Days to test", 30, 120, 60)
    if st.button("Run model check"):
        with st.spinner("Testing..."):
            res = run_check(df, days)
        if not res:
            st.info("Not enough finished matches in that window.")
        else:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Matches tested", res["n"])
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
