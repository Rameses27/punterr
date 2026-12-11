import type { MatchPrediction, SlipLeg, SlipTicket } from "./types";

const NOT_PICKS = new Set(["Goal ranges"]);
const MIN_LEGS: Record<number, number> = { 2: 2, 5: 2, 10: 3 };
const MAX_LEGS: Record<number, number> = { 2: 3, 5: 5, 10: 6 };
const LEG_FLOOR: Record<number, [number, number]> = {
  2: [0.55, 0.55],
  5: [0.5, 0.5],
  10: [0.42, 0.4],
};

function legCandidates(
  preds: MatchPrediction[],
  allowFair: boolean,
  minConf: number,
  banned: Set<string>,
  minProb: number
): SlipLeg[][] {
  const pool: SlipLeg[][] = [];
  preds.forEach((p, idx) => {
    const cands: SlipLeg[] = [];
    for (const m of p.markets) {
      if (NOT_PICKS.has(m.group)) continue;
      if (m.prob < minProb || m.prob >= 0.93) continue;
      if (banned.has(`${p.match_uid}::${m.label}`)) continue;
      const conf = Math.min(0.99, m.prob * p.factor);
      if (conf < minConf) continue;

      const book = p.odds?.[m.label];
      const hasBook = typeof book === "number" && book > 1.04;
      if (!hasBook && !allowFair) continue;

      cands.push({
        match_idx: idx,
        match_uid: p.match_uid,
        comp: p.comp,
        league_name: p.league_name,
        home: p.home,
        away: p.away,
        time: p.kickoff_local,
        label: m.label,
        pick_pretty: m.pretty,
        prob: m.prob,
        conf,
        odds: hasBook ? book : Math.round((1 / m.prob) * 100) / 100,
        odds_source: hasBook ? "Bookie" : "Fair",
      });
    }

    const bestPerBand = new Map<number, SlipLeg>();
    cands.sort((a, b) => b.conf - a.conf);
    for (const c of cands) {
      const band = c.odds < 1.2 ? 0 : c.odds < 1.4 ? 1 : c.odds < 1.7 ? 2 : 3;
      if (!bestPerBand.has(band)) {
        bestPerBand.set(band, c);
      }
    }
    if (bestPerBand.size > 0) {
      pool.push(Array.from(bestPerBand.values()).sort((a, b) => b.conf - a.conf));
    }
  });

  pool.sort((a, b) => b[0].conf - a[0].conf);
  return pool.slice(0, 26);
}

interface BeamState {
  odds: number;
  conf: number;
  prob: number;
  legs: SlipLeg[];
  used: Set<number>;
}

function searchTicket(
  pool: SlipLeg[][],
  target: number,
  locked: SlipLeg[]
): BeamState | null {
  const lo = target * 0.92;
  const hi = target * 1.3;
  const t = Math.trunc(target);
  const minLegs = MIN_LEGS[t] ?? 2;
  const maxLegs = MAX_LEGS[t] ?? 6;

  const used0 = new Set(locked.map((l) => l.match_idx));
  let o0 = 1.0;
  let c0 = 1.0;
  let p0 = 1.0;
  for (const l of locked) {
    o0 *= l.odds;
    c0 *= l.conf;
    p0 *= l.prob;
  }

  let beam: BeamState[] = [{ odds: o0, conf: c0, prob: p0, legs: [...locked], used: used0 }];
  let best: BeamState | null = null;

  for (const cands of pool) {
    if (used0.has(cands[0].match_idx)) continue;
    const nextStates: BeamState[] = [...beam];

    for (const st of beam) {
      if (st.legs.length >= maxLegs) continue;
      for (const leg of cands) {
        const no = st.odds * leg.odds;
        if (no > hi) continue;
        const nextUsed = new Set(st.used);
        nextUsed.add(leg.match_idx);
        const state: BeamState = {
          odds: no,
          conf: st.conf * leg.conf,
          prob: st.prob * leg.prob,
          legs: [...st.legs, leg],
          used: nextUsed,
        };
        nextStates.push(state);
        if (no >= lo && no <= hi && state.legs.length >= minLegs) {
          if (!best || state.conf > best.conf) {
            best = state;
          }
        }
      }
    }

    const groups = new Map<string, BeamState[]>();
    for (const st of nextStates) {
      const progress = Math.min(12, Math.trunc((Math.log(Math.max(st.odds, 1.0)) / Math.log(target)) * 8));
      const key = `${st.legs.length}:${progress}`;
      const list = groups.get(key) ?? [];
      list.push(st);
      groups.set(key, list);
    }

    beam = [];
    for (const grp of groups.values()) {
      grp.sort((a, b) => b.conf - a.conf);
      beam.push(...grp.slice(0, 6));
    }
  }

  return best;
}

export function buildOddsTickets(
  preds: MatchPrediction[],
  targets: readonly number[] = [2, 5, 10],
  priceMode: "auto" | "real" | "any" = "auto",
  lockedByTarget: Record<number, Set<string>> = {},
  bannedByTarget: Record<number, Set<string>> = {}
): SlipTicket[] {
  const out: SlipTicket[] = [];

  for (const target of targets) {
    const t = Math.trunc(target);
    const ban = bannedByTarget[t] ?? new Set<string>();
    const lockKeys = lockedByTarget[t] ?? new Set<string>();
    const [minProb, minConf] = LEG_FLOOR[t] ?? [0.55, 0.55];

    let result: BeamState | null = null;
    for (const [mode, allowFair] of [
      ["real", false],
      ["any", true],
    ] as const) {
      if (priceMode === "real" && mode === "any") break;
      if (priceMode === "any" && mode === "real") continue;

      const pool = legCandidates(preds, allowFair, minConf, ban, minProb);
      const lockLegs: SlipLeg[] = [];
      const seenMatches = new Set<number>();
      for (const cands of pool) {
        for (const c of cands) {
          if (lockKeys.has(`${c.match_uid}::${c.label}`) && !seenMatches.has(c.match_idx)) {
            lockLegs.push(c);
            seenMatches.add(c.match_idx);
          }
        }
      }

      result = searchTicket(pool, target, lockLegs);
      if (result) break;
    }

    if (!result) {
      const n = legCandidates(preds, priceMode !== "real", minConf, ban, minProb).length;
      out.push({
        target: t,
        ok: false,
        legs: [],
        reason: `Only ${n} matches have a qualifying pick right now, not enough to reach ${t}x honestly.`,
      });
      continue;
    }

    const sources = new Set(result.legs.map((l) => l.odds_source));
    const basis =
      sources.size === 1 && sources.has("Bookie")
        ? "Bookmaker prices"
        : sources.size === 1 && sources.has("Fair")
          ? "Model fair odds"
          : "Mixed prices";

    out.push({
      target: t,
      ok: true,
      reason: "",
      total_odds: Math.round(result.odds * 100) / 100,
      joint_prob: result.prob,
      joint_conf: result.conf,
      ev: result.prob * result.odds - 1.0,
      basis,
      legs: result.legs,
    });
  }

  return out;
}
