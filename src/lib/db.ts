import { neon } from "@neondatabase/serverless";
import { ALL, SCOPES } from "./config";
import type {
  BacktestRun,
  CompetitionCoverage,
  MatchPrediction,
  PredictionHistoryRow,
  ProviderState,
} from "./types";

function getSql() {
  const url = process.env.DATABASE_URL?.trim();
  if (!url) {
    throw new Error("DATABASE_URL is not configured.");
  }
  return neon(url);
}

export function hasDatabase(): boolean {
  return Boolean(process.env.DATABASE_URL?.trim());
}

export async function getPredictionsForDate(localDate: string): Promise<MatchPrediction[]> {
  const sql = getSql();
  const rows = await sql`
    SELECT
      match_uid, comp, league_name, local_date, date_utc, kickoff_local, status,
      home, away, home_full, away_full, lh, la, factor, n_recent, agree,
      flags_json, appeal, is_top, best_label, best_pretty, best_prob, best_conf, best_tier,
      markets_json, ah_json, scores_json, odds_json, updated_at
    FROM daily_predictions
    WHERE local_date = ${localDate}
    ORDER BY kickoff_local ASC, appeal DESC
  `;

  return rows.map((r) => ({
    match_uid: String(r.match_uid),
    comp: String(r.comp),
    league_name: String(r.league_name),
    local_date: String(r.local_date),
    date_utc: String(r.date_utc),
    kickoff_local: String(r.kickoff_local),
    status: String(r.status),
    home: String(r.home),
    away: String(r.away),
    home_full: String(r.home_full),
    away_full: String(r.away_full),
    lh: Number(r.lh),
    la: Number(r.la),
    factor: Number(r.factor),
    n_recent: Number(r.n_recent),
    agree: String(r.agree),
    flags: JSON.parse(String(r.flags_json || "[]")),
    appeal: Number(r.appeal),
    is_top: Boolean(r.is_top),
    best_label: r.best_label ? String(r.best_label) : null,
    best_pretty: r.best_pretty ? String(r.best_pretty) : null,
    best_prob: r.best_prob !== null ? Number(r.best_prob) : null,
    best_conf: r.best_conf !== null ? Number(r.best_conf) : null,
    best_tier: r.best_tier ? String(r.best_tier) : null,
    markets: JSON.parse(String(r.markets_json || "[]")),
    ah: JSON.parse(String(r.ah_json || "[]")),
    scores: JSON.parse(String(r.scores_json || "[]")),
    odds: JSON.parse(String(r.odds_json || "{}")),
    updated_at: String(r.updated_at),
  }));
}

export async function getAvailableDates(): Promise<string[]> {
  const sql = getSql();
  const rows = await sql`
    SELECT DISTINCT local_date FROM daily_predictions ORDER BY local_date ASC
  `;
  return rows.map((r) => String(r.local_date));
}

export async function getPredictionHistory(limit = 200): Promise<PredictionHistoryRow[]> {
  const sql = getSql();
  const rows = await sql`
    SELECT
      match_uid, comp, match_date, home, away, market,
      pick_label, prob, conf, tier, fair_odds, best_odds, outcome, created_at
    FROM predictions
    ORDER BY match_date DESC, conf DESC
    LIMIT ${limit}
  `;
  return rows.map((r) => ({
    match_uid: String(r.match_uid),
    comp: String(r.comp),
    match_date: String(r.match_date),
    home: String(r.home),
    away: String(r.away),
    market: String(r.market),
    pick_label: String(r.pick_label),
    prob: Number(r.prob),
    conf: Number(r.conf),
    tier: String(r.tier),
    fair_odds: r.fair_odds !== null ? Number(r.fair_odds) : null,
    best_odds: r.best_odds !== null ? Number(r.best_odds) : null,
    outcome: String(r.outcome),
    created_at: String(r.created_at),
  }));
}

export async function getBacktestRuns(): Promise<BacktestRun[]> {
  const sql = getSql();
  const rows = await sql`
    SELECT days, n_matches, acc_1x2, acc_o25, acc_btts, calib_json, updated_at
    FROM backtest_runs
    ORDER BY days ASC
  `;
  return rows.map((r) => ({
    days: Number(r.days),
    n_matches: Number(r.n_matches),
    acc_1x2: Number(r.acc_1x2),
    acc_o25: Number(r.acc_o25),
    acc_btts: Number(r.acc_btts),
    calib: JSON.parse(String(r.calib_json || "[]")),
    updated_at: String(r.updated_at),
  }));
}

export async function getSystemStatus(): Promise<{
  totalMatches: number;
  lastSyncHours: number | null;
  coverage: CompetitionCoverage[];
  providerStates: ProviderState[];
}> {
  const sql = getSql();
  const [meta] = await sql`
    SELECT COUNT(*)::int AS cnt, MAX(updated_at) AS max_upd FROM matches
  `;
  const covRows = await sql`
    SELECT
      comp,
      SUM(CASE WHEN status = 'FINISHED' THEN 1 ELSE 0 END)::int AS finished,
      MAX(CASE WHEN status = 'FINISHED' THEN date ELSE NULL END) AS last_finished,
      SUM(CASE WHEN status <> 'FINISHED' THEN 1 ELSE 0 END)::int AS upcoming
    FROM matches
    GROUP BY comp
  `;
  const stateRows = await sql`
    SELECT provider, cooldown_until, last_error, updated_at
    FROM provider_state
    ORDER BY provider ASC
  `;

  const covMap = new Map<string, { finished: number; last_finished: string | null; upcoming: number }>();
  for (const r of covRows) {
    covMap.set(String(r.comp), {
      finished: Number(r.finished || 0),
      last_finished: r.last_finished ? String(r.last_finished).slice(0, 10) : null,
      upcoming: Number(r.upcoming || 0),
    });
  }

  const groupOf: Record<string, string> = {};
  for (const [group, codes] of Object.entries(SCOPES)) {
    for (const c of codes) groupOf[c] = group;
  }

  const coverage: CompetitionCoverage[] = Object.entries(ALL).map(([comp, name]) => {
    const entry = covMap.get(comp);
    const finished = entry?.finished ?? 0;
    const status: CompetitionCoverage["status"] =
      finished >= 40 ? "OK" : entry ? "Thin" : "No data";
    return {
      comp,
      group: groupOf[comp] ?? "",
      name,
      finished,
      last_finished: entry?.last_finished ?? null,
      upcoming: entry?.upcoming ?? 0,
      status,
    };
  });

  const maxUpd = meta?.max_upd ? new Date(String(meta.max_upd)) : null;
  const lastSyncHours =
    maxUpd && !Number.isNaN(maxUpd.getTime())
      ? (Date.now() - maxUpd.getTime()) / 3600000
      : null;

  return {
    totalMatches: Number(meta?.cnt ?? 0),
    lastSyncHours,
    coverage,
    providerStates: stateRows.map((r) => ({
      provider: String(r.provider),
      cooldown_until: r.cooldown_until ? String(r.cooldown_until) : null,
      last_error: r.last_error ? String(r.last_error) : null,
      updated_at: String(r.updated_at),
    })),
  };
}
