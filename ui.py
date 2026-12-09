"""Look and feel: one dark 'night match' theme, plus small HTML builders.

Everything dynamic is escaped. HTML is built without blank lines or indentation so
Streamlit's markdown renderer never turns it into a code block.
"""
from html import escape as esc

import streamlit as st

FONTS = ("https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700"
         "&family=Barlow:wght@400;500;600&display=swap")

CSS = """
<style>
@import url('__FONTS__');
:root {
  --bg:#0A110E; --panel:#111B16; --panel2:#16231C; --line:#22342A; --text:#E9F1EC; --muted:#8DA396;
  --accent:#C8F135; --green:#36D27B; --red:#FF5A5F; --amber:#F4B942; --blue:#5AA9FF;
  --display:'Barlow Condensed','Arial Narrow',sans-serif; --body:'Barlow',system-ui,sans-serif;
}
.stApp { font-family: var(--body); }
.block-container { padding-top: 3.6rem; padding-bottom: 3rem; max-width: 1320px; }
h1, h2, h3 { font-family: var(--display) !important; letter-spacing: .01em; }
h1 { font-weight: 700 !important; font-size: 2.6rem !important; }
h2, h3 { font-weight: 600 !important; }
[data-testid="stSidebar"] { border-right: 1px solid var(--line); }
button[data-baseweb="tab"] p { font-family: var(--display); font-size: 1.15rem; font-weight: 600; letter-spacing: .03em; }
.num { font-family: var(--display); font-variant-numeric: tabular-nums; }

/* hero */
.hero { display:flex; align-items:flex-end; justify-content:space-between; gap:1rem; flex-wrap:wrap;
        padding: .2rem 0 1rem; border-bottom: 1px solid var(--line); margin-bottom: 1.1rem; }
.hero .eyebrow { color: var(--accent); font-family: var(--display); font-weight:600; letter-spacing:.18em; font-size:.9rem; text-transform:uppercase; }
.hero .title { font-family: var(--display); font-weight:700; font-size:2.7rem; line-height:1; }
.hero .meta { color: var(--muted); font-size:.92rem; text-align:right; }

/* cards */
.card { background: var(--panel); border:1px solid var(--line); border-radius:14px; padding:14px 16px; margin-bottom:10px; }
.card:hover { border-color:#2F4A3B; }
.card .row { display:flex; align-items:center; justify-content:space-between; gap:.6rem; flex-wrap:wrap; }
.teams { font-family: var(--display); font-weight:600; font-size:1.35rem; line-height:1.15; }
.teams .vs { color: var(--muted); font-weight:500; padding:0 .3rem; }
.pick-label { font-family: var(--display); font-weight:700; font-size:1.75rem; color: var(--accent); line-height:1.1; margin:.15rem 0 .5rem; }
.sub { color: var(--muted); font-size:.86rem; }
.gauge { height:7px; background:var(--panel2); border-radius:99px; overflow:hidden; }
.gauge > i { display:block; height:100%; border-radius:99px; background: linear-gradient(90deg,#1F9E62,var(--accent)); }
.metrics { display:grid; grid-template-columns: repeat(3, 1fr); gap:8px; margin:.7rem 0 .5rem; }
.metrics b { display:block; font-family: var(--display); font-size:1.5rem; font-weight:600; line-height:1; font-variant-numeric: tabular-nums; }
.metrics span { color: var(--muted); font-size:.74rem; text-transform:uppercase; letter-spacing:.08em; }

/* chips */
.chip { display:inline-block; padding:2px 9px; border-radius:99px; font-size:.74rem; font-weight:600; letter-spacing:.02em;
        border:1px solid transparent; margin: 0 5px 4px 0; white-space:nowrap; }
.chip.league { background:var(--panel2); color:var(--muted); border-color:var(--line); }
.chip.safest { background:#12341F; color:var(--green); border-color:#1C5A34; }
.chip.solid  { background:#3A2D0B; color:var(--amber); border-color:#5C4614; }
.chip.lower  { background:#232B27; color:var(--muted); border-color:var(--line); }
.chip.agree  { background:#10294A; color:var(--blue); border-color:#1B467E; }
.chip.split  { background:#40181A; color:var(--red); border-color:#6B2A2D; }
.chip.warn   { background:#3A2D0B; color:var(--amber); border-color:#5C4614; }
.chip.win    { background:#12341F; color:var(--green); border-color:#1C5A34; }
.chip.lose   { background:#40181A; color:var(--red); border-color:#6B2A2D; }
.chip.level  { background:#232B27; color:var(--text); border-color:var(--line); }

/* slips */
.slip-top { display:flex; align-items:center; justify-content:space-between; gap:.5rem; flex-wrap:wrap; }
.slip-x { font-family: var(--display); font-weight:700; font-size:3rem; color: var(--accent); line-height:1; }
.slip-x small { font-size:1rem; color: var(--muted); font-weight:500; letter-spacing:.1em; margin-left:.3rem; }
.slip-grid { display:grid; grid-template-columns: repeat(3, 1fr); gap:8px; margin-top:.6rem; }
.slip-grid b { font-family: var(--display); font-size:1.45rem; font-weight:600; display:block; line-height:1.05; font-variant-numeric: tabular-nums; }
.slip-grid span { color:var(--muted); font-size:.7rem; text-transform:uppercase; letter-spacing:.08em; }
.leg { padding:8px 0; border-top:1px solid var(--line); }
.leg .lt { font-family: var(--display); font-weight:600; font-size:1.12rem; }
.leg .lp { font-size:.92rem; }
.leg .lp b { color: var(--accent); font-weight:600; }
.note { background:var(--panel2); border:1px dashed var(--line); border-radius:10px; padding:10px 12px; color:var(--muted); font-size:.9rem; }

/* live */
.live-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--red); margin-right:6px;
            box-shadow:0 0 0 0 rgba(255,90,95,.7); animation: pulse 1.6s infinite; }
@keyframes pulse { 0%{box-shadow:0 0 0 0 rgba(255,90,95,.6)} 70%{box-shadow:0 0 0 9px rgba(255,90,95,0)} 100%{box-shadow:0 0 0 0 rgba(255,90,95,0)} }
@media (prefers-reduced-motion: reduce) { .live-dot { animation:none; } }
.live-min { color: var(--red); font-family: var(--display); font-weight:700; font-size:1.05rem; }
.score { font-family: var(--display); font-weight:700; font-size:2.3rem; font-variant-numeric: tabular-nums; letter-spacing:.04em; text-align:center; min-width:90px; }
.livecard { display:grid; grid-template-columns: 1fr auto 1fr; align-items:center; gap:10px; }
.livecard .h { text-align:right; } .livecard .a { text-align:left; }
.events { margin-top:.5rem; padding-top:.5rem; border-top:1px solid var(--line); font-size:.88rem; color:var(--muted); }
.events span { display:inline-block; margin-right:12px; }
.strip { display:flex; gap:10px; overflow-x:auto; padding-bottom:6px; margin-bottom:.8rem; }
.strip .s { flex:0 0 auto; background:var(--panel); border:1px solid var(--line); border-left:3px solid var(--red); border-radius:10px; padding:8px 12px; min-width:190px; }
.strip .s b { font-family: var(--display); font-size:1.2rem; font-weight:600; }
@media (max-width: 768px) { .block-container { padding-left:.8rem; padding-right:.8rem; } .hero .title { font-size:2rem; } .score { font-size:1.8rem; } }
</style>
""".replace("__FONTS__", FONTS)


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def pct(x: float) -> str:
    return f"{x:.0%}"


def chip(text: str, kind: str = "league") -> str:
    return f'<span class="chip {kind}">{esc(str(text))}</span>'


def tier_chip(tier: str) -> str:
    return chip(tier, {"Safest": "safest", "Solid": "solid"}.get(tier, "lower"))


def agree_chip(label: str) -> str:
    return chip(f"Models: {label}", "split" if label == "Split" else "agree")


def state_chip(state: str) -> str:
    kind = {"won": "win", "winning": "win", "lost": "lose", "losing": "lose"}.get(state, "level")
    text = {"won": "Won", "lost": "Lost", "winning": "Winning", "losing": "Losing",
            "level": "Level / refund", "push": "Refund", "pending": "Pending"}.get(state, state.title())
    return chip(text, kind)


def hero(eyebrow: str, title: str, meta: str) -> None:
    st.markdown(
        f'<div class="hero"><div><div class="eyebrow">{esc(eyebrow)}</div>'
        f'<div class="title">{esc(title)}</div></div><div class="meta">{meta}</div></div>',
        unsafe_allow_html=True,
    )


def pick_card(c: dict, league: str, live_state: str | None = None) -> str:
    p = c["p"]
    price = p["odds"].get(c["label"])
    live_chip = chip("LIVE", "lose") if live_state == "IN_PLAY" else ""
    flags = "".join(chip(f, "warn") for f in p["flags"])
    return (
        '<div class="card">'
        f'<div class="row"><div>{chip(league)}{live_chip}</div><div class="sub num">{esc(p["time"])}</div></div>'
        f'<div class="teams">{esc(p["home"])}<span class="vs">v</span>{esc(p["away"])}</div>'
        f'<div class="pick-label">{esc(c["pick_pretty"])}</div>'
        f'<div class="gauge"><i style="width:{min(100, c["prob"] * 100):.0f}%"></i></div>'
        '<div class="metrics">'
        f'<div><b>{pct(c["prob"])}</b><span>probability</span></div>'
        f'<div><b>{1 / c["prob"]:.2f}</b><span>fair odds</span></div>'
        f'<div><b>{f"{price:.2f}" if price else "–"}</b><span>best price</span></div></div>'
        f'<div>{tier_chip(c["tier"])}{agree_chip(p["agree"])}{chip("Confidence " + pct(c["conf"]), "lower")}{flags}</div>'
        '</div>'
    )


def slip_head(tk: dict) -> str:
    edge = tk["ev"]
    edge_txt = f"{edge:+.0%}" if tk["basis"] != "Model fair odds" else "n/a"
    return (
        '<div class="card" style="margin-bottom:0;border-bottom-left-radius:0;border-bottom-right-radius:0">'
        f'<div class="slip-top"><div class="slip-x">{tk["target"]}<small>x slip</small></div>'
        f'<div>{chip(tk["basis"], "agree" if tk["basis"] == "Bookmaker prices" else "warn")}'
        f'{chip(str(len(tk["legs"])) + " legs", "lower")}</div></div>'
        '<div class="slip-grid">'
        f'<div><b>{tk["total_odds"]:.2f}</b><span>total odds</span></div>'
        f'<div><b>{pct(tk["joint_prob"])}</b><span>win chance</span></div>'
        f'<div><b>{edge_txt}</b><span>edge</span></div></div></div>'
    )


def leg_row(leg: dict, league: str, state: str | None = None) -> str:
    src = "bookmaker" if leg["odds_source"] == "Bookie" else "model fair"
    return (
        '<div class="leg">'
        f'<div class="lt">{esc(leg["home"])} <span class="sub">v</span> {esc(leg["away"])}'
        f' <span class="sub num">{esc(leg["time"])} · {esc(league)}</span></div>'
        f'<div class="lp">{esc(leg["pick_pretty"])} · <b class="num">@{leg["odds"]:.2f}</b>'
        f' <span class="sub">({src}, {pct(leg["prob"])})</span> {state_chip(state) if state else ""}</div></div>'
    )


def live_card(m: dict, picks: list[tuple[str, str]]) -> str:
    """m: a board row. picks: [(pick label as text, state)] for this match."""
    live = m["status"] == "IN_PLAY"
    minute = (f'<span class="live-dot"></span><span class="live-min">{esc(m["minute"])}</span>' if live
              else f'<span class="sub num">{esc(m["minute"] or m["date"].strftime("%H:%M"))}</span>')
    hg = "–" if m["hg"] is None else m["hg"]
    ag = "–" if m["ag"] is None else m["ag"]
    icon = {"goal": "⚽", "red": "🟥", "yellow": "🟨"}
    evs = "".join(
        f'<span>{icon[e["kind"]]} {esc(e["minute"])} {esc(e["player"])}'
        f'{" (" + esc(e["note"]) + ")" if e["note"] else ""}</span>'
        for e in m["events"] if e["kind"] in icon
    )
    pk = "".join(f'<div class="sub" style="margin-top:4px">{esc(t)} {state_chip(s)}</div>' for t, s in picks)
    return (
        '<div class="card">'
        f'<div class="row"><div>{chip(m["league"])}</div><div>{minute}</div></div>'
        '<div class="livecard">'
        f'<div class="teams h">{esc(m["home"])}</div>'
        f'<div class="score">{hg}<span class="sub"> : </span>{ag}</div>'
        f'<div class="teams a">{esc(m["away"])}</div></div>'
        f'{"<div class=events>" + evs + "</div>" if evs else ""}{pk}</div>'
    )


def live_strip(rows: list[dict]) -> str:
    items = "".join(
        f'<div class="s"><span class="live-dot"></span><span class="live-min">{esc(m["minute"])}</span>'
        f'<div><b>{esc(m["home"])} {m["hg"] if m["hg"] is not None else 0}'
        f' : {m["ag"] if m["ag"] is not None else 0} {esc(m["away"])}</b></div>'
        f'<div class="sub">{esc(m["league"])}</div></div>'
        for m in rows
    )
    return f'<div class="strip">{items}</div>'


def note(text: str) -> None:
    st.markdown(f'<div class="note">{esc(text)}</div>', unsafe_allow_html=True)
