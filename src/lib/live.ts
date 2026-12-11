import { ALL, ESPN_LEAGUES, TZ } from "./config";
import type { LiveEvent, LiveMatch, PickLiveState } from "./types";

const BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer";

function americanToDecimal(value: unknown): number | null {
  if (value === null || value === undefined) return null;
  let vStr = String(value).trim().toUpperCase();
  if (!vStr) return null;
  if (vStr === "EVEN" || vStr === "EV") return 2.0;
  vStr = vStr.replace(/^\+/, "");
  const n = Number(vStr);
  if (Number.isNaN(n) || n === 0) return null;
  if (n > 0) return Math.round((1 + n / 100) * 1000) / 1000;
  return Math.round((1 + 100 / Math.abs(n)) * 1000) / 1000;
}

function parseLine(value: unknown): number | null {
  if (value === null || value === undefined) return null;
  const s = String(value).trim().replace(/^o/i, "").replace(/^u/i, "");
  const n = Number(s);
  return Number.isNaN(n) ? null : n;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function extractPrices(competition: any): Record<string, number> {
  const out: Record<string, number> = {};
  const oddsList = competition?.odds;
  if (!Array.isArray(oddsList) || oddsList.length === 0) return out;
  const o0 = oddsList[0];

  const ml = o0?.moneyline ?? {};
  for (const [side, label] of [
    ["home", "Home win"],
    ["away", "Away win"],
    ["draw", "Draw"],
  ] as const) {
    const dec = americanToDecimal(ml?.[side]?.close?.odds ?? ml?.[side]?.open?.odds);
    if (dec && dec > 1.01) out[label] = dec;
  }

  const tot = o0?.total ?? {};
  const line = parseLine(tot?.over?.close?.line ?? tot?.over?.open?.line ?? o0?.overUnder);
  if (line !== null && [0.5, 1.5, 2.5, 3.5, 4.5].includes(line)) {
    const ov = americanToDecimal(tot?.over?.close?.odds ?? tot?.over?.open?.odds);
    const un = americanToDecimal(tot?.under?.close?.odds ?? tot?.under?.open?.odds);
    if (ov && ov > 1.01) out[`Over ${line} goals`] = ov;
    if (un && un > 1.01) out[`Under ${line} goals`] = un;
  }

  return out;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function parseState(status: any): [string, string] {
  const stType = status?.type ?? {};
  const state = stType.state;
  const name = stType.name ?? "";
  if (state === "in") return ["IN_PLAY", String(status?.displayClock || "LIVE")];
  if (state === "post") {
    const mapped =
      name === "STATUS_POSTPONED"
        ? "POSTPONED"
        : name === "STATUS_CANCELED"
          ? "CANCELLED"
          : "FINISHED";
    return [mapped, String(stType.shortDetail || "FT")];
  }
  return ["TIMED", ""];
}

function toIntOrNull(v: unknown): number | null {
  if (v === null || v === undefined || v === "") return null;
  const n = Number(v);
  return Number.isNaN(n) ? null : Math.trunc(n);
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function parseScoreboard(js: any, comp: string): LiveMatch[] {
  const rows: LiveMatch[] = [];
  for (const ev of js?.events ?? []) {
    const c = (ev?.competitions ?? [{}])[0];
    const teams = Object.fromEntries(
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      (c?.competitors ?? []).map((t: any) => [t.homeAway, t])
    );
    const h = teams.home;
    const a = teams.away;
    if (!h || !a) continue;

    const [status, minute] = parseState(ev?.status);
    const dt = new Date(ev?.date);
    if (Number.isNaN(dt.getTime())) continue;

    const timeLocal = new Intl.DateTimeFormat("en-GB", {
      timeZone: TZ,
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(dt);

    const events: LiveEvent[] = [];
    for (const d of c?.details ?? []) {
      const kind = d?.redCard ? "red" : d?.scoringPlay ? "goal" : null;
      if (!kind) continue;
      const athletes = d?.athletesInvolved ?? [];
      const who = athletes[0]?.shortName ?? "";
      const txt = d?.ownGoal ? `${who} (OG)` : d?.penaltyKick ? `${who} (P)` : who;
      events.push({
        min: String(d?.clock?.displayValue ?? ""),
        kind,
        team: d?.team?.id === h.id ? "home" : "away",
        text: txt,
      });
    }

    const hTeam = h.team ?? {};
    const aTeam = a.team ?? {};
    rows.push({
      comp,
      league: ALL[comp] ?? comp,
      date: dt.toISOString(),
      time_local: timeLocal,
      status,
      minute,
      home: String(hTeam.shortDisplayName || hTeam.displayName || hTeam.name || ""),
      away: String(aTeam.shortDisplayName || aTeam.displayName || aTeam.name || ""),
      home_full: String(hTeam.displayName || hTeam.name || ""),
      away_full: String(aTeam.displayName || aTeam.name || ""),
      hg: status !== "TIMED" ? toIntOrNull(h.score) : null,
      ag: status !== "TIMED" ? toIntOrNull(a.score) : null,
      events,
      prices: extractPrices(c),
    });
  }
  return rows;
}

export function windowForDay(localDate: string): [string, string] {
  const base = new Date(`${localDate}T12:00:00Z`);
  const d0 = new Date(base.getTime() - 86400000).toISOString().slice(0, 10).replace(/-/g, "");
  const d1 = new Date(base.getTime() + 86400000).toISOString().slice(0, 10).replace(/-/g, "");
  return [d0, d1];
}

export async function fetchBoard(
  comps: string[],
  d0: string,
  d1: string
): Promise<{ rows: LiveMatch[]; notes: string[] }> {
  const rows: LiveMatch[] = [];
  const notes: string[] = [];

  await Promise.all(
    comps.map(async (comp) => {
      const slug = ESPN_LEAGUES[comp];
      if (!slug) return;
      try {
        const url = `${BASE}/${slug}/scoreboard?dates=${d0}-${d1}&limit=200`;
        const res = await fetch(url, {
          headers: { "User-Agent": "football-predictor/2.0" },
          cache: "no-store",
        });
        if (!res.ok) {
          notes.push(`${comp}: HTTP ${res.status}`);
          return;
        }
        const js = await res.json();
        rows.push(...parseScoreboard(js, comp));
      } catch (err) {
        notes.push(`${comp}: ${err instanceof Error ? err.message : "fetch error"}`);
      }
    })
  );

  rows.sort((a, b) => a.date.localeCompare(b.date));
  return { rows, notes };
}

export function pickState(
  label: string,
  hg: number | null,
  ag: number | null,
  status: string
): PickLiveState {
  if (hg === null || ag === null || !["IN_PLAY", "FINISHED"].includes(status)) {
    return "pending";
  }

  let ok: boolean | null = null;
  if (label === "Home win") ok = hg > ag;
  else if (label === "Draw") ok = hg === ag;
  else if (label === "Away win") ok = ag > hg;
  else if (label === "Home or Draw") ok = hg >= ag;
  else if (label === "Away or Draw") ok = ag >= hg;
  else if (label === "Home or Away") ok = hg !== ag;
  else if (label === "BTTS Yes") ok = hg > 0 && ag > 0;
  else if (label === "BTTS No") ok = hg === 0 || ag === 0;
  else if (label.startsWith("Over ")) {
    const n = Number(label.split(" ")[1]);
    ok = hg + ag > n;
  } else if (label.startsWith("Under ")) {
    const n = Number(label.split(" ")[1]);
    ok = hg + ag < n;
  } else if (label.startsWith("Draw no bet:")) {
    if (hg === ag) return "push";
    ok = label.endsWith("Home") ? hg > ag : ag > hg;
  }

  if (ok === null) return "pending";

  const isIrreversible =
    status === "FINISHED" ||
    (label.startsWith("Over ") && ok) ||
    (label === "BTTS Yes" && ok) ||
    (label.startsWith("Under ") && !ok) ||
    (label === "BTTS No" && !ok);

  if (isIrreversible) return ok ? "won" : "lost";
  return ok ? "winning" : "losing";
}
