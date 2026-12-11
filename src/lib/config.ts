export const TZ = "Africa/Lagos";

export const TOP5: Record<string, string> = {
  PL: "Premier League",
  PD: "La Liga",
  SA: "Serie A",
  BL1: "Bundesliga",
  FL1: "Ligue 1",
};

export const EUROPE: Record<string, string> = {
  CL: "Champions League",
  EL: "Europa League",
  UECL: "Conference League",
};

export const OTHERS: Record<string, string> = {
  DED: "Eredivisie",
  PPL: "Primeira Liga",
  ELC: "Championship",
};

export const WORLD: Record<string, [string, string]> = {
  SCO: ["Scottish Premiership", "sco.1"],
  BEL: ["Belgian Pro League", "bel.1"],
  TUR: ["Turkish Super Lig", "tur.1"],
  GRE: ["Greek Super League", "gre.1"],
  AUT: ["Austrian Bundesliga", "aut.1"],
  SUI: ["Swiss Super League", "sui.1"],
  DEN: ["Danish Superliga", "den.1"],
  SWE: ["Allsvenskan", "swe.1"],
  NOR: ["Eliteserien", "nor.1"],
  RUS: ["Russian Premier League", "rus.1"],
  ENG3: ["English League One", "eng.3"],
  ESP2: ["Spanish Segunda", "esp.2"],
  ITA2: ["Italian Serie B", "ita.2"],
  GER2: ["German 2. Bundesliga", "ger.2"],
  FRA2: ["French Ligue 2", "fra.2"],
  USA: ["MLS", "usa.1"],
  MEX: ["Liga MX", "mex.1"],
  BRA: ["Brazilian Serie A", "bra.1"],
  ARG: ["Argentine Primera", "arg.1"],
  COL: ["Colombian Primera A", "col.1"],
  CHI: ["Chilean Primera", "chi.1"],
  JPN: ["J1 League", "jpn.1"],
  KOR: ["K League 1", "kor.1"],
  CHN: ["Chinese Super League", "chn.1"],
  AUS: ["A-League Men", "aus.1"],
  KSA: ["Saudi Pro League", "ksa.1"],
  RSA: ["South African PSL", "rsa.1"],
  LIB: ["Copa Libertadores", "conmebol.libertadores"],
  SUD: ["Copa Sudamericana", "conmebol.sudamericana"],
  CAFCL: ["CAF Champions League", "caf.champions"],
};

export const WORLD_NAMES: Record<string, string> = Object.fromEntries(
  Object.entries(WORLD).map(([code, [name]]) => [code, name])
);

export const ALL: Record<string, string> = {
  ...EUROPE,
  ...TOP5,
  ...OTHERS,
  ...WORLD_NAMES,
};

export const SCOPES: Record<string, string[]> = {
  Europe: Object.keys(EUROPE),
  "Top 5": Object.keys(TOP5),
  "Other top leagues": Object.keys(OTHERS),
  World: Object.keys(WORLD),
};

export const ESPN_LEAGUES: Record<string, string> = {
  CL: "uefa.champions",
  EL: "uefa.europa",
  UECL: "uefa.europa.conf",
  PL: "eng.1",
  PD: "esp.1",
  SA: "ita.1",
  BL1: "ger.1",
  FL1: "fra.1",
  DED: "ned.1",
  PPL: "por.1",
  ELC: "eng.2",
  ...Object.fromEntries(Object.entries(WORLD).map(([code, [, slug]]) => [code, slug])),
};

export const TARGETS = [2, 5, 10] as const;

export const PRICE_MODES = [
  { label: "Auto (real prices first)", value: "auto" },
  { label: "Bookmaker prices only", value: "real" },
  { label: "Allow model fair odds", value: "any" },
] as const;

export type PriceMode = (typeof PRICE_MODES)[number]["value"];

export function todayInLagos(): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: TZ,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());
  const y = parts.find((p) => p.type === "year")?.value ?? "2026";
  const m = parts.find((p) => p.type === "month")?.value ?? "01";
  const d = parts.find((p) => p.type === "day")?.value ?? "01";
  return `${y}-${m}-${d}`;
}
