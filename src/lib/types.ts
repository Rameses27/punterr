export interface MarketProb {
  group: string;
  label: string;
  pretty: string;
  prob: number;
  fair_odds: number | null;
  best_odds: number | null;
  edge: number | null;
}

export interface AsianHandicapLine {
  label: string;
  raw_label: string;
  fair_prob: number;
  win: number;
  half_win: number;
  push: number;
  fair_odds: number | null;
}

export interface ScoreProb {
  score: string;
  prob: number;
}

export interface MatchPrediction {
  match_uid: string;
  comp: string;
  league_name: string;
  local_date: string;
  date_utc: string;
  kickoff_local: string;
  status: string;
  home: string;
  away: string;
  home_full: string;
  away_full: string;
  lh: number;
  la: number;
  factor: number;
  n_recent: number;
  agree: string;
  flags: string[];
  appeal: number;
  is_top: boolean;
  best_label: string | null;
  best_pretty: string | null;
  best_prob: number | null;
  best_conf: number | null;
  best_tier: string | null;
  markets: MarketProb[];
  ah: AsianHandicapLine[];
  scores: ScoreProb[];
  odds: Record<string, number>;
  updated_at: string;
}

export interface SlipLeg {
  match_idx: number;
  match_uid: string;
  comp: string;
  league_name: string;
  home: string;
  away: string;
  time: string;
  label: string;
  pick_pretty: string;
  prob: number;
  conf: number;
  odds: number;
  odds_source: "Bookie" | "Fair";
}

export interface SlipTicket {
  target: number;
  ok: boolean;
  reason: string;
  total_odds?: number;
  joint_prob?: number;
  joint_conf?: number;
  ev?: number;
  basis?: "Bookmaker prices" | "Model fair odds" | "Mixed prices";
  legs: SlipLeg[];
}

export type PickLiveState = "won" | "lost" | "winning" | "losing" | "push" | "pending";

export interface LiveEvent {
  min: string;
  kind: "goal" | "red";
  team: "home" | "away";
  text: string;
}

export interface LiveMatch {
  comp: string;
  league: string;
  date: string;
  time_local: string;
  status: "IN_PLAY" | "TIMED" | "FINISHED" | string;
  minute: string;
  home: string;
  away: string;
  home_full: string;
  away_full: string;
  hg: number | null;
  ag: number | null;
  events: LiveEvent[];
  prices: Record<string, number>;
}

export interface PredictionHistoryRow {
  match_uid: string;
  comp: string;
  match_date: string;
  home: string;
  away: string;
  market: string;
  pick_label: string;
  prob: number;
  conf: number;
  tier: string;
  fair_odds: number | null;
  best_odds: number | null;
  outcome: string;
  created_at: string;
}

export interface BacktestCalibRow {
  Band?: string;
  Avg_probability: number;
  Actually_won: number;
  Count?: number;
}

export interface BacktestRun {
  days: number;
  n_matches: number;
  acc_1x2: number;
  acc_o25: number;
  acc_btts: number;
  calib: BacktestCalibRow[];
  updated_at: string;
}

export interface CompetitionCoverage {
  comp: string;
  group: string;
  name: string;
  finished: number;
  last_finished: string | null;
  upcoming: number;
  status: "OK" | "Thin" | "No data";
}

export interface ProviderState {
  provider: string;
  cooldown_until: string | null;
  last_error: string | null;
  updated_at: string;
}
