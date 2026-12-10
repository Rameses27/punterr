"""Dixon-Coles style Poisson model + Elo agreement & full Asian Handicap settlement.

Every goals-based market (1X2, over/under, BTTS, correct score, handicaps, clean
sheets...) is read from one 0..10 scoreline probability matrix, so they stay consistent.
"""
<<<<<<< HEAD
import math
=======
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

N = 11          # scorelines 0..10 goals per team
RHO = -0.08     # Dixon-Coles low-score correction
_K = np.arange(N)
_I, _J = np.indices((N, N))


# ----------------------------------------------------------------- ratings
@dataclass
class Model:
    teams: dict
    mu: float
    h: float
    att: np.ndarray
    dfn: np.ndarray
    counts: dict        # matches played in the last 365 days
    last_played: dict
    elo: dict = field(default_factory=dict)

    def knows(self, t):
        return t in self.teams

    def lambdas(self, home, away):
        i, j = self.teams[home], self.teams[away]
        return (
            float(np.exp(self.mu + self.h + self.att[i] - self.dfn[j])),
            float(np.exp(self.mu + self.att[j] - self.dfn[i])),
        )

    def rating(self, t):
        i = self.teams[t]
        return float(self.att[i] + self.dfn[i])

    def elo_1x2(self, home, away, home_adv=55.0):
        """Simple Elo-based (home, draw, away) probabilities for model agreement."""
        rh = self.elo.get(home, 1500.0) + home_adv
        ra = self.elo.get(away, 1500.0)
        exp_h = 1.0 / (1.0 + 10.0 ** ((ra - rh) / 400.0))
        diff = abs(rh - ra)
        p_draw = max(0.14, 0.28 * np.exp(-((diff / 260.0) ** 2)))
        p_home = (1.0 - p_draw) * exp_h
        p_away = (1.0 - p_draw) * (1.0 - exp_h)
        return float(p_home), float(p_draw), float(p_away)


def _compute_elo(d: pd.DataFrame, k_base: float = 20.0, home_adv: float = 55.0) -> dict[str, float]:
    """Chronological Elo ratings over finished matches."""
    ratings: dict[str, float] = {}
    ordered = d.sort_values("date")
    for r in ordered.itertuples():
        rh = ratings.get(r.home, 1500.0)
        ra = ratings.get(r.away, 1500.0)
        eh = 1.0 / (1.0 + 10.0 ** ((ra - (rh + home_adv)) / 400.0))
        hg, ag = int(r.hg), int(r.ag)
        actual = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
        gd = abs(hg - ag)
        mult = 1.0 if gd <= 1 else (1.5 if gd == 2 else (1.75 + (gd - 3) / 8.0))
        delta = k_base * mult * (actual - eh)
        ratings[r.home] = rh + delta
        ratings[r.away] = ra - delta
    return ratings


def fit(df, now, half_life=200.0, lam=1.0):
    """Time-weighted Poisson regression: recent matches count more."""
    d = df[(df.status == "FINISHED")].dropna(subset=["hg", "ag"])
    teams = {t: i for i, t in enumerate(sorted(set(d.home) | set(d.away)))}
    n = len(teams)
    hi, ai = d.home.map(teams).to_numpy(), d.away.map(teams).to_numpy()
    yh, ya = d.hg.to_numpy(float), d.ag.to_numpy(float)
    age = (now - d.date).dt.total_seconds().to_numpy() / 86400
    w = 0.5 ** (np.clip(age, 0, None) / half_life)

    def f(p):
        mu, h, a, dd = p[0], p[1], p[2:2 + n], p[2 + n:]
        eh, ea = mu + h + a[hi] - dd[ai], mu + a[ai] - dd[hi]
        lh, la = np.exp(eh), np.exp(ea)
        nll = (w * (lh - yh * eh)).sum() + (w * (la - ya * ea)).sum() + lam * (a @ a + dd @ dd)
        rh, ra = w * (lh - yh), w * (la - ya)
        g = np.zeros_like(p)
        g[0], g[1] = rh.sum() + ra.sum(), rh.sum()
        g[2:2 + n] = np.bincount(hi, rh, n) + np.bincount(ai, ra, n) + 2 * lam * a
        g[2 + n:] = -np.bincount(ai, rh, n) - np.bincount(hi, ra, n) + 2 * lam * dd
        return nll, g

    x0 = np.zeros(2 + 2 * n)
    x0[0] = 0.1
    p = minimize(f, x0, jac=True, method="L-BFGS-B").x

    recent = d[d.date >= now - pd.Timedelta(days=365)]
    counts = pd.concat([recent.home, recent.away]).value_counts().to_dict()
    last = {}
    for side in ("home", "away"):
        for t, dt in d.groupby(side).date.max().items():
            last[t] = max(last.get(t, dt), dt)
    elo = _compute_elo(d)
    return Model(teams, p[0], p[1], p[2:2 + n], p[2 + n:], counts, last, elo)


# ----------------------------------------------------------------- markets
def score_matrix(lh, la, rho=RHO):
    P = np.outer(poisson.pmf(_K, lh), poisson.pmf(_K, la))     # rows: home goals
    P[0, 0] *= 1 - lh * la * rho
    P[0, 1] *= 1 + lh * rho
    P[1, 0] *= 1 + la * rho
    P[1, 1] *= 1 - rho
    return P / P.sum()


MARKETS = []    # (group, label, fn(home_goals, away_goals) -> bool); "Home"/"Away" = team names


def _add(group, label, fn):
    MARKETS.append((group, label, fn))


_add("Result", "Home win", lambda h, a: h > a)
_add("Result", "Draw", lambda h, a: h == a)
_add("Result", "Away win", lambda h, a: h < a)
_add("Double chance", "Home or Draw", lambda h, a: h >= a)
_add("Double chance", "Home or Away", lambda h, a: h != a)
_add("Double chance", "Draw or Away", lambda h, a: h <= a)
for _x in (0.5, 1.5, 2.5, 3.5, 4.5):
    _add("Total goals", f"Over {_x} goals", lambda h, a, x=_x: h + a > x)
    _add("Total goals", f"Under {_x} goals", lambda h, a, x=_x: h + a < x)
_add("BTTS", "BTTS Yes", lambda h, a: (h > 0) & (a > 0))
_add("BTTS", "BTTS No", lambda h, a: (h == 0) | (a == 0))
_add("BTTS", "BTTS & Over 2.5", lambda h, a: (h > 0) & (a > 0) & (h + a > 2.5))
_add("BTTS", "BTTS & Under 2.5", lambda h, a: (h > 0) & (a > 0) & (h + a < 2.5))
for _x in (0.5, 1.5, 2.5):
    _add("Team goals", f"Home over {_x} goals", lambda h, a, x=_x: h > x)
    _add("Team goals", f"Away over {_x} goals", lambda h, a, x=_x: a > x)
_add("Team goals", "Home under 1.5 goals", lambda h, a: h < 1.5)
_add("Team goals", "Away under 1.5 goals", lambda h, a: a < 1.5)
for _x in (1.5, 2.5):
    _add("Handicap", f"Home -{_x}", lambda h, a, x=_x: h - a > x)
    _add("Handicap", f"Away -{_x}", lambda h, a, x=_x: a - h > x)
    _add("Handicap", f"Home +{_x}", lambda h, a, x=_x: h - a > -x)
    _add("Handicap", f"Away +{_x}", lambda h, a, x=_x: a - h > -x)
_add("Clean sheet", "Home clean sheet", lambda h, a: a == 0)
_add("Clean sheet", "Away clean sheet", lambda h, a: h == 0)
_add("Clean sheet", "Home win to nil", lambda h, a: (h > a) & (a == 0))
_add("Clean sheet", "Away win to nil", lambda h, a: (a > h) & (h == 0))
_add("Goal ranges", "0-1 goals", lambda h, a: h + a <= 1)
_add("Goal ranges", "2-3 goals", lambda h, a: (h + a >= 2) & (h + a <= 3))
_add("Goal ranges", "4+ goals", lambda h, a: h + a >= 4)

FN = {l: fn for _, l, fn in MARKETS}
GROUP = {l: g for g, l, _ in MARKETS}
NOT_PICKS = ("Draw no bet", "Goal ranges", "Asian Handicap")

AH_LINES = (-1.5, -1.0, -0.75, -0.5, -0.25, 0.25, 0.5, 0.75, 1.0, 1.5)


def _ah_probs(P, side: str, line: float) -> dict:
    """Compute full Asian Handicap settlement probabilities (win, half_win, push, half_loss, loss, fair_prob)."""
    diff = (_I - _J) if side == "Home" else (_J - _I)
    net = diff + line  # positive = win, 0 = push, +-0.25 = half win/loss
    w = float(P[net >= 0.5].sum())
    hw = float(P[np.isclose(net, 0.25)].sum())
    push = float(P[np.isclose(net, 0.0)].sum())
    hl = float(P[np.isclose(net, -0.25)].sum())
    loss = float(P[net <= -0.5].sum())
    denom = 1.0 - push - 0.5 * hw - 0.5 * hl
    fair_prob = (w + 0.5 * hw) / denom if denom > 1e-9 else 0.5
    return {
        "win": w,
        "half_win": hw,
        "push": push,
        "half_loss": hl,
        "loss": loss,
        "fair_prob": float(np.clip(fair_prob, 0.0, 1.0)),
    }


def asian_handicap_for(P) -> list[dict]:
    """Detailed Asian Handicap breakdown for Home and Away across whole/half/quarter lines."""
    rows = []
    for side in ("Home", "Away"):
        for line in AH_LINES:
            sign = f"+{line:g}" if line > 0 else f"{line:g}"
            label = f"{side} AH {sign}"
            st = _ah_probs(P, side, line)
            rows.append({"label": label, "side": side, "line": line, **st})
    return rows


def markets_for(P):
    out = [(g, l, float(P[fn(_I, _J)].sum())) for g, l, fn in MARKETS]
    ph, pa = float(np.tril(P, -1).sum()), float(np.triu(P, 1).sum())
    out += [
        ("Draw no bet", "Draw no bet: Home", ph / (ph + pa)),
        ("Draw no bet", "Draw no bet: Away", pa / (ph + pa)),
    ]
    for ah in asian_handicap_for(P):
        out.append(("Asian Handicap", ah["label"], ah["fair_prob"]))
    return out


def top_scores(P, k=6):
    idx = np.argsort(P, axis=None)[::-1][:k]
    return [(f"{i}-{j}", float(P[i, j])) for i, j in (np.unravel_index(x, P.shape) for x in idx)]


def pretty(label, home, away):
    return label.replace("Home", home).replace("Away", away)


# ----------------------------------------------------------------- picks & agreement
def data_factor(model, home, away):
    """Lower confidence when we have few recent matches for a team."""
    n = min(model.counts.get(home, 0), model.counts.get(away, 0))
    return min(1.0, n / 15) ** 0.5, n


def short_rest(model, team, kickoff, days=3):
    last = model.last_played.get(team)
    return last is not None and pd.Timedelta(0) <= kickoff - last < pd.Timedelta(days=days)


def model_agreement(model: Model, home: str, away: str, markets: list[tuple[str, str, float]]) -> tuple[float, str]:
    """Compare Dixon-Coles 1X2 distribution with Elo 1X2 distribution.

    Returns (multiplier in [0.92, 1.03], label: 'High' | 'Moderate' | 'Split').
    """
    pm = {l: p for _, l, p in markets}
    dc = np.array([pm["Home win"], pm["Draw"], pm["Away win"]])
    el = np.array(model.elo_1x2(home, away))
    # L1 distance in [0, 2]; 0 = identical, >0.35 = notable disagreement
    l1 = float(np.abs(dc - el).sum())
    same_fav = int(np.argmax(dc)) == int(np.argmax(el))
    if same_fav and l1 < 0.20:
        return 1.02, "High"
    if l1 < 0.38:
        return 0.99, "Moderate"
    return 0.93, "Split"


def best_pick(markets, hide_above=0.93):
    """Most likely market for a match. Near-certain markets (e.g. Over 0.5) are
    skipped by default because bookmakers barely pay on them."""
    c = [m for m in markets if m[0] not in NOT_PICKS and m[2] <= hide_above]
    return max(c, key=lambda m: m[2], default=None)


def tier(conf):
    return "Safest" if conf >= 0.80 else "Solid" if conf >= 0.70 else "Lower confidence"


<<<<<<< HEAD
MIN_LEGS = {2: 2, 5: 3, 10: 4}
MAX_LEGS = {2: 3, 5: 5, 10: 7}


# (smallest leg probability, smallest leg confidence) per ticket size: a 10x ticket cannot be
# built from near-certain legs, so it is allowed riskier ones (and its win chance says so)
LEG_FLOOR = {2: (0.55, 0.55), 5: (0.50, 0.50), 10: (0.42, 0.40)}


def _leg_candidates(preds: list[dict], allow_fair: bool, min_conf: float,
                    banned: frozenset, min_prob: float = 0.55) -> list[list[dict]]:
    """Up to 4 qualifying legs per match (one is used per ticket), with a real or fair price."""
    pool = []
    for idx, p in enumerate(preds):
        cands = []
        for g, label, prob in p["markets"]:
            if g in NOT_PICKS or not (min_prob <= prob < 0.93) or (idx, label) in banned:
                continue
            conf = min(0.99, prob * p["factor"])
            if conf < min_conf:
                continue
            book = (p.get("odds") or {}).get(label)
            has_book = bool(book and book > 1.04)
            if not has_book and not allow_fair:
                continue
            cands.append({
                "match_idx": idx, "comp": p["comp"], "home": p["home"], "away": p["away"],
                "time": p["time"], "label": label, "pick_pretty": pretty(label, p["home"], p["away"]),
                "prob": float(prob), "conf": float(conf),
                "odds": float(book) if has_book else round(1.0 / prob, 2),
                "odds_source": "Bookie" if has_book else "Fair",
            })
        # keep the most confident leg in each price band, so every match can offer a short,
        # medium or longer price (a ticket needs a mix of prices to reach 5x or 10x)
        best_per_band: dict[int, dict] = {}
        for c in sorted(cands, key=lambda c: -c["conf"]):
            band = 0 if c["odds"] < 1.2 else 1 if c["odds"] < 1.4 else 2 if c["odds"] < 1.7 else 3
            best_per_band.setdefault(band, c)
        if best_per_band:
            pool.append(sorted(best_per_band.values(), key=lambda c: -c["conf"]))
    pool.sort(key=lambda cs: -cs[0]["conf"])
    return pool[:26]


def _search_ticket(pool: list[list[dict]], target: float, locked: list[dict]):
    """Beam search: highest joint confidence whose total odds land in the target band."""
    lo, hi = target * 0.92, target * 1.30
    t = int(target)
    min_legs, max_legs = MIN_LEGS.get(t, 2), MAX_LEGS.get(t, 6)
    used0 = frozenset(l["match_idx"] for l in locked)
    o0, c0, p0 = 1.0, 1.0, 1.0
    for l in locked:
        o0, c0, p0 = o0 * l["odds"], c0 * l["conf"], p0 * l["prob"]
    beam = [(o0, c0, p0, tuple(locked), used0)]
    best = None
    for cands in pool:
        if cands[0]["match_idx"] in used0:
            continue
        new = list(beam)
        for odds, conf, prob, legs, used in beam:
            if len(legs) >= max_legs:
                continue
            for leg in cands:
                no = odds * leg["odds"]
                if no > hi:
                    continue
                state = (no, conf * leg["conf"], prob * leg["prob"], legs + (leg,),
                         used | {leg["match_idx"]})
                new.append(state)
                if lo <= no <= hi and len(state[3]) >= min_legs and (best is None or state[1] > best[1]):
                    best = state
        # keep the best few states for every (number of legs, progress towards the target odds),
        # otherwise high-confidence short-price states crowd out the ones that can reach the target
        groups: dict[tuple, list] = {}
        for st_ in new:
            progress = min(12, int(math.log(max(st_[0], 1.0)) / math.log(target) * 8))
            groups.setdefault((len(st_[3]), progress), []).append(st_)
        beam = [st_ for grp in groups.values() for st_ in sorted(grp, key=lambda x: -x[1])[:6]]
    return best


def build_odds_tickets(
    preds: list[dict],
    targets: tuple[float, ...] = (2.0, 5.0, 10.0),
    price_mode: str = "auto",
    locked: dict | None = None,
    banned: dict | None = None,
) -> list[dict]:
    """One entry per target (2x / 5x / 10x). Each is {"ok": bool, "reason": str, ...}.

    * At most one leg per match, and the total odds must really land near the target;
      if they cannot, the ticket says so instead of showing a wrong total.
    * price_mode "real" uses only bookmaker prices; "any" also allows model fair odds;
      "auto" tries real prices first and falls back per ticket.
    * locked / banned: {target: set((match_idx, label))} so the UI can keep or swap legs.
    """
    locked, banned = locked or {}, banned or {}
    out = []
    for target in targets:
        t = int(target)
        ban = frozenset(banned.get(t, ()))
        min_prob, min_conf = LEG_FLOOR.get(t, (0.55, 0.55))
        lock_keys = set(locked.get(t, ()))
        result, basis = None, None
        for mode, allow_fair in (("real", False), ("any", True)):
            if price_mode == "real" and mode == "any":
                break
            if price_mode == "any" and mode == "real":
                continue
            pool = _leg_candidates(preds, allow_fair, min_conf, ban, min_prob)
            lock_legs = []
            for cands in pool:
                lock_legs += [c for c in cands if (c["match_idx"], c["label"]) in lock_keys]
            seen = set()
            lock_legs = [l for l in lock_legs if not (l["match_idx"] in seen or seen.add(l["match_idx"]))]
            result = _search_ticket(pool, float(target), lock_legs)
            if result:
                basis = mode
                break
        if not result:
            n = len(_leg_candidates(preds, price_mode != "real", min_conf, ban, min_prob))
            out.append({"target": t, "ok": False, "legs": [],
                        "reason": f"Only {n} matches have a qualifying pick right now, "
                                  f"not enough to reach {t}x honestly."})
            continue
        tot, jconf, jprob, legs, _ = result
        sources = {l["odds_source"] for l in legs}
        out.append({
            "target": t, "ok": True, "reason": "",
            "total_odds": round(tot, 2), "joint_prob": float(jprob), "joint_conf": float(jconf),
            "ev": float(jprob * tot - 1.0),
            "basis": "Bookmaker prices" if sources == {"Bookie"} else
                     ("Model fair odds" if sources == {"Fair"} else "Mixed prices"),
            "legs": list(legs),
        })
    return out
=======
def build_odds_tickets(
    preds: list[dict],
    targets: tuple[float, ...] = (2.0, 5.0, 10.0),
) -> list[dict]:
    """Build daily recommended accumulator tickets targeting ~2x, ~5x, and ~10x total odds.

    Enforces at most one leg per match and maximizes joint confidence while staying
    close to each target odds band.
    """
    if not preds:
        return []

    # Collect up to 2 high-probability candidate markets per match (between 55% and 92%)
    per_match: list[list[dict]] = []
    for idx, p in enumerate(preds):
        cands = []
        for g, label, prob in p["markets"]:
            if g in NOT_PICKS or not (0.55 <= prob <= 0.92):
                continue
            book_odds = (p.get("odds") or {}).get(label)
            odds_val = float(book_odds) if book_odds and book_odds > 1.01 else round(1.0 / prob, 2)
            odds_src = "Bookie" if (book_odds and book_odds > 1.01) else "Fair"
            conf = min(0.99, prob * p["factor"])
            cands.append({
                "match_idx": idx,
                "comp": p["comp"],
                "home": p["home"],
                "away": p["away"],
                "time": p["time"],
                "label": label,
                "pick_pretty": pretty(label, p["home"], p["away"]),
                "prob": float(prob),
                "conf": float(conf),
                "odds": odds_val,
                "odds_source": odds_src,
            })
        cands.sort(key=lambda x: -x["conf"])
        if cands:
            per_match.append(cands[:2])

    if not per_match:
        return []

    # Flatten and rank top match-unique pools; beam search over matches
    # Sort matches by their best leg confidence so safest matches are explored first
    per_match.sort(key=lambda cs: -cs[0]["conf"])
    pool = per_match[:18]

    tickets = []
    for target in targets:
        lo, hi = target * 0.80, target * 1.35
        max_legs = 3 if target <= 2.5 else (5 if target <= 6.0 else 7)

        # Beam state: (total_odds, joint_conf, joint_prob, legs_tuple, used_match_idxs)
        beam = [(1.0, 1.0, 1.0, (), frozenset())]
        best_in_band = None
        best_closest = None

        for match_cands in pool:
            new_beam = list(beam)
            for tot_o, j_conf, j_prob, legs, used in beam:
                if len(legs) >= max_legs:
                    continue
                for leg in match_cands:
                    if leg["match_idx"] in used:
                        continue
                    no = tot_o * leg["odds"]
                    if no > hi * 1.15:
                        continue
                    nc = j_conf * leg["conf"]
                    np_ = j_prob * leg["prob"]
                    nlegs = legs + (leg,)
                    nused = used | {leg["match_idx"]}
                    state = (no, nc, np_, nlegs, nused)
                    new_beam.append(state)

                    if lo <= no <= hi:
                        if best_in_band is None or nc > best_in_band[1]:
                            best_in_band = state
                    if best_closest is None or abs(no - target) < abs(best_closest[0] - target):
                        if len(nlegs) >= 1:
                            best_closest = state

            # Keep top 50 states balanced between highest confidence and proximity to target
            new_beam.sort(key=lambda s: (-(s[1]), abs(s[0] - target)))
            beam = new_beam[:50]

        chosen = best_in_band or best_closest
        if chosen and chosen[3]:
            tot_o, j_conf, j_prob, legs, _ = chosen
            tickets.append({
                "target": int(target),
                "total_odds": round(tot_o, 2),
                "joint_prob": float(j_prob),
                "joint_conf": float(j_conf),
                "legs": list(legs),
            })

    return tickets
>>>>>>> c6b612b8a0efbd44fb323c199ab0154477b348c7


def settle_market(label: str, hg: int, ag: int) -> str:
    """Grade a finished match against any market label.

    Returns one of: 'won', 'lost', 'push', 'half_win', 'half_loss'.
    """
    if label in FN:
        return "won" if bool(FN[label](hg, ag)) else "lost"
    if label == "Draw no bet: Home":
        return "push" if hg == ag else ("won" if hg > ag else "lost")
    if label == "Draw no bet: Away":
        return "push" if hg == ag else ("won" if ag > hg else "lost")
    if " AH " in label:
        side, line_str = label.split(" AH ")
        line = float(line_str)
        diff = (hg - ag) if side == "Home" else (ag - hg)
        net = diff + line
        if net >= 0.5:
            return "won"
        if np.isclose(net, 0.25):
            return "half_win"
        if np.isclose(net, 0.0):
            return "push"
        if np.isclose(net, -0.25):
            return "half_loss"
        return "lost"
    return "lost"


# ----------------------------------------------------------------- honesty check
def backtest(df, now, days=60):
    """Refit on data older than `days`, then predict the matches since."""
    d = df[df.status == "FINISHED"].dropna(subset=["hg", "ag"])
    cutoff = now - pd.Timedelta(days=days)
    train, test = d[d.date < cutoff], d[d.date >= cutoff]
    m = fit(train, cutoff)
    recs, n, res_hit, o25, btts = [], 0, 0, [], []
    for r in test.itertuples():
        if not (m.knows(r.home) and m.knows(r.away)):
            continue
        hg, ag = int(r.hg), int(r.ag)
        mk = {l: p for g, l, p in markets_for(score_matrix(*m.lambdas(r.home, r.away)))}
        n += 1
        pick = max(("Home win", "Draw", "Away win"), key=mk.get)
        res_hit += bool(FN[pick](hg, ag))
        o25.append((mk["Over 2.5 goals"] > 0.5) == bool(FN["Over 2.5 goals"](hg, ag)))
        btts.append((mk["BTTS Yes"] > 0.5) == bool(FN["BTTS Yes"](hg, ag)))
        recs += [(mk[l], bool(FN[l](hg, ag))) for l in FN if GROUP[l] not in NOT_PICKS and mk[l] >= 0.5]
    if not n:
        return None
    c = pd.DataFrame(recs, columns=["p", "hit"])
    c["Predicted"] = pd.cut(c.p, [0.5, 0.6, 0.7, 0.8, 0.9, 0.93, 1.0], include_lowest=True)
    calib = c.groupby("Predicted", observed=True).agg(
        Picks=("hit", "size"), Avg_probability=("p", "mean"), Actually_won=("hit", "mean")
    ).reset_index()
    calib["Predicted"] = calib["Predicted"].astype(str)
    return dict(
        n=n, acc_1x2=res_hit / n, acc_o25=float(np.mean(o25)),
        acc_btts=float(np.mean(btts)), calib=calib,
    )
