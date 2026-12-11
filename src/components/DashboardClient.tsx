"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  IconActivity,
  IconChartBar,
  IconLock,
  IconSearch,
  IconServer,
  IconSoccerField,
  IconSparkles,
  IconStarFilled,
} from "@tabler/icons-react";
import {
  PRICE_MODES,
  SCOPES,
  TARGETS,
  todayInLagos,
  type PriceMode,
} from "@/lib/config";
import { pickState } from "@/lib/live";
import { buildOddsTickets } from "@/lib/slips";
import type {
  BacktestRun,
  CompetitionCoverage,
  LiveMatch,
  MatchPrediction,
  PredictionHistoryRow,
  ProviderState,
} from "@/lib/types";
import { AccuracyTab, SystemTab } from "./AccuracySystemTabs";
import { AgreeChip, Chip, InfoNote, StateChip, TierChip } from "./Chips";
import { LiveTab } from "./LiveTab";
import { MatchDetailPanel } from "./MatchDetailPanel";
import { SlipsSection } from "./SlipsSection";

type TabId = "home" | "live" | "matches" | "accuracy" | "system";

export function DashboardClient({
  initialProtected,
  initialAuthenticated,
}: {
  initialProtected: boolean;
  initialAuthenticated: boolean;
}) {
  const [authenticated, setAuthenticated] = useState(
    !initialProtected || initialAuthenticated
  );
  const [passwordInput, setPasswordInput] = useState("");
  const [authError, setAuthError] = useState("");
  const [authLoading, setAuthLoading] = useState(false);

  const [tab, setTab] = useState<TabId>("home");
  const [date, setDate] = useState<string>(todayInLagos);
  const [availableDates, setAvailableDates] = useState<string[]>([]);
  const [scopes, setScopes] = useState<string[]>(Object.keys(SCOPES));
  const [minConf, setMinConf] = useState<number>(65);
  const [hideShort, setHideShort] = useState<boolean>(true);
  const [priceMode, setPriceMode] = useState<PriceMode>("auto");
  const [strict, setStrict] = useState<boolean>(true);
  const [refreshSeconds, setRefreshSeconds] = useState<number>(60);

  const [predictions, setPredictions] = useState<MatchPrediction[]>([]);
  const [predLoading, setPredLoading] = useState<boolean>(true);
  const [predError, setPredError] = useState<string | null>(null);

  const [liveRows, setLiveRows] = useState<LiveMatch[]>([]);
  const [liveNotes, setLiveNotes] = useState<string[]>([]);
  const [liveFetchedAt, setLiveFetchedAt] = useState<string | null>(null);

  const [history, setHistory] = useState<PredictionHistoryRow[]>([]);
  const [backtests, setBacktests] = useState<BacktestRun[]>([]);
  const [systemData, setSystemData] = useState<{
    totalMatches: number;
    lastSyncHours: number | null;
    coverage: CompetitionCoverage[];
    providerStates: ProviderState[];
    env: { databaseUrl: boolean; appPassword: boolean };
  } | null>(null);

  // Slips lock/ban state
  const [lockedByTarget, setLockedByTarget] = useState<Record<number, Set<string>>>({
    2: new Set(),
    5: new Set(),
    10: new Set(),
  });
  const [bannedByTarget, setBannedByTarget] = useState<Record<number, Set<string>>>({
    2: new Set(),
    5: new Set(),
    10: new Set(),
  });

  // Matches tab search/sort/selection
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState<"Time" | "Confidence" | "Appeal">("Time");
  const [selectedMatch, setSelectedMatch] = useState<MatchPrediction | null>(null);

  // Pinned live matches
  const [pins, setPins] = useState<Set<string>>(() => {
    if (typeof window === "undefined") return new Set();
    try {
      const raw = localStorage.getItem("fp_pins");
      return raw ? new Set(JSON.parse(raw)) : new Set();
    } catch {
      return new Set();
    }
  });

  const handleTogglePin = (label: string) => {
    setPins((prev) => {
      const next = new Set(prev);
      if (next.has(label)) next.delete(label);
      else next.add(label);
      try {
        localStorage.setItem("fp_pins", JSON.stringify(Array.from(next)));
      } catch {}
      return next;
    });
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthLoading(true);
    setAuthError("");
    try {
      const res = await fetch("/api/auth", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password: passwordInput }),
      });
      if (res.ok) {
        setAuthenticated(true);
      } else {
        const data = await res.json().catch(() => ({}));
        setAuthError(data.error || "Wrong password.");
      }
    } finally {
      setAuthLoading(false);
    }
  };

  // Fetch predictions for selected date
  useEffect(() => {
    if (!authenticated) return;
    let cancelled = false;
    setPredLoading(true);
    setPredError(null);
    fetch(`/api/predictions?date=${encodeURIComponent(date)}`)
      .then(async (res) => {
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.error || `HTTP ${res.status}`);
        }
        return res.json();
      })
      .then((data) => {
        if (cancelled) return;
        setPredictions(data.predictions ?? []);
        setAvailableDates(data.availableDates ?? []);
        setSelectedMatch(null);
      })
      .catch((err) => {
        if (!cancelled) setPredError(err.message);
      })
      .finally(() => {
        if (!cancelled) setPredLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [authenticated, date]);

  // Allowed competition codes
  const allowedComps = useMemo(() => {
    const s = new Set<string>();
    for (const sc of scopes) {
      for (const code of SCOPES[sc] ?? []) s.add(code);
    }
    return s;
  }, [scopes]);

  const shown = useMemo(
    () => predictions.filter((p) => allowedComps.has(p.comp)),
    [predictions, allowedComps]
  );

  const activeCompsKey = useMemo(
    () => Array.from(new Set(shown.map((p) => p.comp))).sort().join(","),
    [shown]
  );

  // Live ESPN fetch + polling
  const fetchLive = useCallback(async () => {
    if (!authenticated || !activeCompsKey) {
      setLiveRows([]);
      return;
    }
    try {
      const res = await fetch(
        `/api/live?date=${encodeURIComponent(date)}&comps=${encodeURIComponent(activeCompsKey)}`
      );
      if (!res.ok) return;
      const data = await res.json();
      setLiveRows(data.rows ?? []);
      setLiveNotes(data.notes ?? []);
      setLiveFetchedAt(data.fetchedAt ?? new Date().toISOString());
    } catch {}
  }, [authenticated, date, activeCompsKey]);

  useEffect(() => {
    fetchLive();
    const id = setInterval(fetchLive, refreshSeconds * 1000);
    return () => clearInterval(id);
  }, [fetchLive, refreshSeconds]);

  // Lazy-load Accuracy & System tabs
  useEffect(() => {
    if (!authenticated || tab !== "accuracy") return;
    fetch("/api/accuracy")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) {
          setHistory(d.history ?? []);
          setBacktests(d.backtests ?? []);
        }
      })
      .catch(() => {});
  }, [authenticated, tab]);

  useEffect(() => {
    if (!authenticated || tab !== "system") return;
    fetch("/api/system")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setSystemData(d);
      })
      .catch(() => {});
  }, [authenticated, tab]);

  // Derived picks, slips, value picks
  const liveByKey = useMemo(() => {
    const m = new Map<string, LiveMatch>();
    for (const r of liveRows) {
      m.set(`${r.comp}|${r.home}|${r.away}`, r);
    }
    return m;
  }, [liveRows]);

  const picks = useMemo(() => {
    const maxProb = hideShort ? 0.93 : 1.0;
    const out: Array<{
      p: MatchPrediction;
      label: string;
      pick_pretty: string;
      prob: number;
      conf: number;
      tier: string;
    }> = [];
    for (const p of shown) {
      const cands = p.markets.filter(
        (m) => m.group !== "Goal ranges" && m.prob < maxProb
      );
      if (cands.length === 0) continue;
      cands.sort((a, b) => b.prob - a.prob);
      const top = cands[0];
      const conf = Math.min(0.99, top.prob * p.factor);
      const tier = conf >= 0.78 ? "Safest" : conf >= 0.68 ? "Strong" : "Lean";
      out.push({
        p,
        label: top.label,
        pick_pretty: top.pretty,
        prob: top.prob,
        conf,
        tier,
      });
    }
    out.sort((a, b) => b.conf - a.conf);
    return out;
  }, [shown, hideShort]);

  const visiblePicks = useMemo(
    () => picks.filter((c) => c.conf * 100 >= minConf),
    [picks, minConf]
  );

  const elig = useMemo(
    () =>
      shown.filter(
        (p) =>
          !strict ||
          (p.factor >= 0.8 && p.n_recent >= 10 && p.agree !== "Split")
      ),
    [shown, strict]
  );

  const tickets = useMemo(
    () =>
      buildOddsTickets(elig, TARGETS, priceMode, lockedByTarget, bannedByTarget),
    [elig, priceMode, lockedByTarget, bannedByTarget]
  );

  const picksMap = useMemo(() => {
    const m = new Map<string, Array<{ text: string; label: string }>>();
    for (const c of visiblePicks.slice(0, 12)) {
      const k = `${c.p.comp}|${c.p.home}|${c.p.away}`;
      const list = m.get(k) ?? [];
      list.push({ text: c.pick_pretty, label: c.label });
      m.set(k, list);
    }
    for (const tk of tickets) {
      for (const leg of tk.legs) {
        const k = `${leg.comp}|${leg.home}|${leg.away}`;
        const list = m.get(k) ?? [];
        list.push({ text: `${leg.pick_pretty} (${tk.target}x slip)`, label: leg.label });
        m.set(k, list);
      }
    }
    return m;
  }, [visiblePicks, tickets]);

  const valueRows = useMemo(() => {
    const out: Array<{
      uid: string;
      match: string;
      league: string;
      pick: string;
      prob: number;
      price: number;
      edge: number;
    }> = [];
    for (const p of shown) {
      for (const m of p.markets) {
        const o = p.odds?.[m.label];
        if (
          o &&
          m.prob >= 0.3 &&
          m.prob * o - 1 >= 0.05 &&
          m.group !== "Goal ranges"
        ) {
          out.push({
            uid: `${p.match_uid}::${m.label}`,
            match: `${p.home} v ${p.away}`,
            league: p.league_name,
            pick: m.pretty,
            prob: m.prob,
            price: o,
            edge: m.prob * o - 1,
          });
        }
      }
    }
    out.sort((a, b) => b.edge - a.edge);
    return out.slice(0, 8);
  }, [shown]);

  const handleToggleLock = (target: number, legKey: string) => {
    setLockedByTarget((prev) => {
      const next = { ...prev };
      const set = new Set(prev[target] ?? []);
      if (set.has(legKey)) set.delete(legKey);
      else set.add(legKey);
      next[target] = set;
      return next;
    });
  };

  const handleBanLeg = (target: number, legKey: string) => {
    setBannedByTarget((prev) => {
      const next = { ...prev };
      const set = new Set(prev[target] ?? []);
      set.add(legKey);
      next[target] = set;
      return next;
    });
    setLockedByTarget((prev) => {
      const next = { ...prev };
      const set = new Set(prev[target] ?? []);
      set.delete(legKey);
      next[target] = set;
      return next;
    });
  };

  const handleResetSlip = (target: number) => {
    setLockedByTarget((prev) => ({ ...prev, [target]: new Set() }));
    setBannedByTarget((prev) => ({ ...prev, [target]: new Set() }));
  };

  if (!authenticated) {
    return (
      <div className="flex min-h-screen items-center justify-center p-4">
        <form
          onSubmit={handleLogin}
          className="w-full max-w-sm rounded-2xl border border-border-strong bg-surface p-6 shadow-2xl"
        >
          <div className="flex items-center gap-2 text-xs uppercase tracking-widest text-emerald-400">
            <IconLock className="h-4 w-4" />
            Private Access
          </div>
          <h1 className="mt-2 text-2xl font-bold tracking-tight">Football Predictor</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Enter the site password to continue.
          </p>
          <input
            type="password"
            value={passwordInput}
            onChange={(e) => setPasswordInput(e.target.value)}
            placeholder="Password"
            className="mt-4 w-full rounded-xl border border-border bg-surface-muted px-3.5 py-2.5 text-sm text-foreground outline-none focus:border-emerald-500/60"
            autoFocus
          />
          {authError && <p className="mt-2 text-xs text-rose-400">{authError}</p>}
          <button
            type="submit"
            disabled={authLoading}
            className="mt-4 w-full rounded-xl bg-foreground py-2.5 text-sm font-semibold text-background transition-opacity hover:opacity-90 disabled:opacity-50"
          >
            {authLoading ? "Checking..." : "Unlock"}
          </button>
        </form>
      </div>
    );
  }

  const liveNow = liveRows.filter((r) => r.status === "IN_PLAY");
  const bestByUid = new Map(picks.map((c) => [c.p.match_uid, c]));
  const filteredMatches = shown
    .filter((p) => {
      const q = searchQuery.trim().toLowerCase();
      if (!q) return true;
      return `${p.home} ${p.away} ${p.league_name}`.toLowerCase().includes(q);
    })
    .sort((a, b) => {
      if (sortBy === "Confidence") {
        return (
          (bestByUid.get(b.match_uid)?.conf ?? 0) -
          (bestByUid.get(a.match_uid)?.conf ?? 0)
        );
      }
      if (sortBy === "Appeal") return b.appeal - a.appeal;
      return a.kickoff_local.localeCompare(b.kickoff_local);
    });

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 space-y-6">
      {/* Hero */}
      <header className="relative overflow-hidden rounded-3xl border border-border-strong bg-gradient-to-br from-surface via-surface to-emerald-950/20 p-6 sm:p-8">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
              <IconSparkles className="h-3.5 w-3.5" />
              Football Predictor · Neon + GitHub Actions
            </div>
            <h1 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
              {new Date(`${date}T12:00:00Z`).toLocaleDateString("en-GB", {
                weekday: "long",
                day: "numeric",
                month: "long",
              })}
            </h1>
            <p className="mt-1.5 text-sm text-muted-foreground">
              {shown.length} matches · {liveNow.length} live now · Dixon-Coles &amp; Elo ratings
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              className="rounded-xl border border-border bg-surface-muted px-3 py-2 text-xs font-medium text-foreground outline-none focus:border-emerald-500/50"
            />
            {availableDates.slice(-4).map((d) => (
              <button
                key={d}
                onClick={() => setDate(d)}
                className={`rounded-xl px-3 py-2 text-xs font-medium transition-colors ${
                  d === date
                    ? "bg-foreground text-background"
                    : "border border-border bg-surface-muted text-muted-foreground hover:text-foreground"
                }`}
              >
                {d.slice(5)}
              </button>
            ))}
          </div>
        </div>

        {/* Controls Bar */}
        <div className="mt-6 grid grid-cols-1 gap-4 border-t border-border pt-5 md:grid-cols-2 xl:grid-cols-4">
          <div>
            <div className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground mb-1.5">
              Competitions
            </div>
            <div className="flex flex-wrap gap-1.5">
              {Object.keys(SCOPES).map((sc) => {
                const active = scopes.includes(sc);
                return (
                  <button
                    key={sc}
                    onClick={() =>
                      setScopes((prev) =>
                        prev.includes(sc) ? prev.filter((x) => x !== sc) : [...prev, sc]
                      )
                    }
                    className={`rounded-lg px-2.5 py-1 text-xs font-medium transition-colors ${
                      active
                        ? "bg-emerald-500/20 text-emerald-200 border border-emerald-500/40"
                        : "border border-border bg-surface-muted text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    {sc}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between text-[11px] font-medium uppercase tracking-wider text-muted-foreground mb-1.5">
              <span>Min confidence</span>
              <span className="tabular-nums text-foreground">{minConf}%</span>
            </div>
            <input
              type="range"
              min={50}
              max={90}
              step={5}
              value={minConf}
              onChange={(e) => setMinConf(Number(e.target.value))}
              className="w-full accent-emerald-500"
            />
            <label className="mt-1.5 flex items-center gap-2 text-xs text-muted-foreground cursor-pointer">
              <input
                type="checkbox"
                checked={hideShort}
                onChange={(e) => setHideShort(e.target.checked)}
                className="accent-emerald-500"
              />
              Hide near-certain picks (&gt;93%)
            </label>
          </div>

          <div>
            <div className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground mb-1.5">
              Slip pricing
            </div>
            <select
              value={priceMode}
              onChange={(e) => setPriceMode(e.target.value as PriceMode)}
              className="w-full rounded-xl border border-border bg-surface-muted px-3 py-1.5 text-xs text-foreground outline-none"
            >
              {PRICE_MODES.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
            <label className="mt-1.5 flex items-center gap-2 text-xs text-muted-foreground cursor-pointer">
              <input
                type="checkbox"
                checked={strict}
                onChange={(e) => setStrict(e.target.checked)}
                className="accent-emerald-500"
              />
              Strict quality filter
            </label>
          </div>

          <div>
            <div className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground mb-1.5">
              Live refresh interval
            </div>
            <div className="flex gap-1.5">
              {[30, 60, 90, 120].map((s) => (
                <button
                  key={s}
                  onClick={() => setRefreshSeconds(s)}
                  className={`flex-1 rounded-lg py-1.5 text-xs font-medium tabular-nums transition-colors ${
                    refreshSeconds === s
                      ? "bg-foreground text-background"
                      : "border border-border bg-surface-muted text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {s}s
                </button>
              ))}
            </div>
          </div>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav className="flex flex-wrap gap-1.5 border-b border-border pb-3">
        {(
          [
            { id: "home", label: "Home", icon: IconSparkles },
            { id: "live", label: `Live (${liveNow.length})`, icon: IconActivity },
            { id: "matches", label: `Matches (${shown.length})`, icon: IconSoccerField },
            { id: "accuracy", label: "Accuracy", icon: IconChartBar },
            { id: "system", label: "System", icon: IconServer },
          ] as const
        ).map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition-colors ${
              tab === id
                ? "bg-foreground text-background"
                : "bg-surface text-muted-foreground hover:bg-surface-muted hover:text-foreground border border-border"
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </nav>

      {/* Main Content */}
      {predError && (
        <InfoNote>
          <span className="text-rose-400 font-medium">Database error:</span> {predError}
        </InfoNote>
      )}

      {tab === "home" && (
        <div className="space-y-8">
          {/* Live Strip */}
          {liveNow.length > 0 && (
            <div className="flex gap-2.5 overflow-x-auto pb-1">
              {liveNow.slice(0, 12).map((m) => (
                <div
                  key={`${m.comp}|${m.home}|${m.away}`}
                  className="shrink-0 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2 text-xs"
                >
                  <div className="flex items-center gap-2 text-[10px] text-emerald-300 font-semibold">
                    <span>{m.minute || "LIVE"}</span>
                    <span>·</span>
                    <span>{m.league}</span>
                  </div>
                  <div className="mt-0.5 font-medium text-foreground tabular-nums">
                    {m.home} {m.hg ?? 0}–{m.ag ?? 0} {m.away}
                  </div>
                </div>
              ))}
            </div>
          )}

          {predLoading ? (
            <InfoNote>Loading predictions from Neon PostgreSQL...</InfoNote>
          ) : shown.length === 0 ? (
            <InfoNote>
              No predictable matches found on {date} for the selected competitions. Pick another
              date above or add competitions.
            </InfoNote>
          ) : (
            <>
              {/* Safest Picks */}
              <section className="space-y-3">
                <div>
                  <h2 className="text-xl font-semibold tracking-tight">Safest picks</h2>
                  <p className="text-xs text-muted-foreground">
                    One pick per match: highest-probability market, adjusted for sample size, rest
                    days, and model agreement.
                  </p>
                </div>

                {visiblePicks.length === 0 ? (
                  <InfoNote>
                    No picks reach {minConf}% minimum confidence. Lower the slider above.
                  </InfoNote>
                ) : (
                  <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2 lg:grid-cols-3">
                    {visiblePicks.slice(0, 9).map((c) => {
                      const live = liveByKey.get(
                        `${c.p.comp}|${c.p.home}|${c.p.away}`
                      );
                      const liveSt = live
                        ? pickState(c.label, live.hg, live.ag, live.status)
                        : "pending";
                      return (
                        <div
                          key={c.p.match_uid}
                          onClick={() => {
                            setSelectedMatch(c.p);
                            setTab("matches");
                          }}
                          className="cursor-pointer rounded-2xl border border-border bg-surface p-4 transition-all hover:border-border-strong hover:bg-surface-muted/60"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <Chip>{c.p.league_name}</Chip>
                            <div className="flex items-center gap-1.5">
                              <StateChip state={liveSt} />
                              <TierChip tier={c.tier} />
                            </div>
                          </div>
                          <div className="mt-3 text-sm font-semibold text-foreground">
                            {c.p.home}{" "}
                            <span className="font-normal text-muted-foreground">v</span>{" "}
                            {c.p.away}
                          </div>
                          <div className="mt-2 flex items-baseline justify-between">
                            <span className="text-base font-bold text-emerald-300">
                              {c.pick_pretty}
                            </span>
                            <span className="tabular-nums text-sm font-semibold text-foreground">
                              {Math.round(c.prob * 100)}%
                            </span>
                          </div>
                          <div className="mt-2.5 flex items-center justify-between text-[11px] text-muted-foreground">
                            <span>
                              {c.p.kickoff_local} · xG {c.p.lh.toFixed(2)}–{c.p.la.toFixed(2)}
                            </span>
                            <AgreeChip agree={c.p.agree} />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>

              {/* Daily Slips */}
              <section className="space-y-3">
                <div>
                  <h2 className="text-xl font-semibold tracking-tight">
                    Daily slips: 2x · 5x · 10x
                  </h2>
                  <p className="text-xs text-muted-foreground">
                    Total odds fix the win chance (~1 in 2, ~1 in 5, ~1 in 10). Lock a leg to keep
                    it or swap it for the next best.
                  </p>
                </div>
                <SlipsSection
                  tickets={tickets}
                  liveByKey={liveByKey}
                  lockedByTarget={lockedByTarget}
                  bannedByTarget={bannedByTarget}
                  onToggleLock={handleToggleLock}
                  onBanLeg={handleBanLeg}
                  onResetSlip={handleResetSlip}
                />
              </section>

              {/* Value Picks */}
              <section className="space-y-3">
                <div>
                  <h2 className="text-xl font-semibold tracking-tight">Value picks</h2>
                  <p className="text-xs text-muted-foreground">
                    Edge = model probability × bookmaker price − 1. Treat edges above +15% with
                    caution (injuries or lineups may not be priced in).
                  </p>
                </div>
                {valueRows.length === 0 ? (
                  <InfoNote>
                    No clear value (+5% edge or more) against the current bookmaker prices.
                  </InfoNote>
                ) : (
                  <div className="overflow-x-auto rounded-2xl border border-border bg-surface">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-border bg-surface-muted text-xs uppercase tracking-wider text-muted-foreground">
                        <tr>
                          <th className="px-4 py-2.5">Match</th>
                          <th className="px-4 py-2.5">League</th>
                          <th className="px-4 py-2.5">Pick</th>
                          <th className="px-4 py-2.5 text-right">Model</th>
                          <th className="px-4 py-2.5 text-right">Best price</th>
                          <th className="px-4 py-2.5 text-right">Edge</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {valueRows.map((r) => (
                          <tr key={r.uid} className="hover:bg-white/[0.02]">
                            <td className="px-4 py-2.5 font-medium">{r.match}</td>
                            <td className="px-4 py-2.5 text-xs text-muted-foreground">
                              {r.league}
                            </td>
                            <td className="px-4 py-2.5 text-slate-200">{r.pick}</td>
                            <td className="px-4 py-2.5 text-right tabular-nums">
                              {Math.round(r.prob * 100)}%
                            </td>
                            <td className="px-4 py-2.5 text-right tabular-nums">
                              {r.price.toFixed(2)}
                            </td>
                            <td className="px-4 py-2.5 text-right tabular-nums font-semibold text-emerald-400">
                              +{Math.round(r.edge * 100)}%
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          )}
        </div>
      )}

      {tab === "live" && (
        <LiveTab
          rows={liveRows}
          notes={liveNotes}
          fetchedAt={liveFetchedAt}
          refreshSeconds={refreshSeconds}
          picksMap={picksMap}
          pins={pins}
          onTogglePin={handleTogglePin}
          onManualRefresh={fetchLive}
        />
      )}

      {tab === "matches" && (
        <div className="space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="relative flex-1 max-w-md">
              <IconSearch className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search team or league, e.g. Arsenal or MLS"
                className="w-full rounded-xl border border-border bg-surface pl-9 pr-3 py-2 text-sm text-foreground outline-none focus:border-emerald-500/50"
              />
            </div>
            <div className="flex gap-1.5">
              {(["Time", "Confidence", "Appeal"] as const).map((s) => (
                <button
                  key={s}
                  onClick={() => setSortBy(s)}
                  className={`rounded-xl px-3 py-1.5 text-xs font-medium transition-colors ${
                    sortBy === s
                      ? "bg-foreground text-background"
                      : "border border-border bg-surface text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          {selectedMatch && (
            <MatchDetailPanel
              match={selectedMatch}
              onClose={() => setSelectedMatch(null)}
            />
          )}

          {filteredMatches.length === 0 ? (
            <InfoNote>No matches to list for this date and filter.</InfoNote>
          ) : (
            <div className="overflow-x-auto rounded-2xl border border-border bg-surface">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-border bg-surface-muted text-xs uppercase tracking-wider text-muted-foreground">
                  <tr>
                    <th className="px-3 py-2.5 w-8"></th>
                    <th className="px-3 py-2.5">Time</th>
                    <th className="px-3 py-2.5">League</th>
                    <th className="px-3 py-2.5">Match</th>
                    <th className="px-3 py-2.5 text-right">Home</th>
                    <th className="px-3 py-2.5 text-right">Draw</th>
                    <th className="px-3 py-2.5 text-right">Away</th>
                    <th className="px-3 py-2.5 text-right">O2.5</th>
                    <th className="px-3 py-2.5 text-right">BTTS</th>
                    <th className="px-3 py-2.5">Top pick</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {filteredMatches.map((p) => {
                    const pm = Object.fromEntries(
                      p.markets.map((m) => [m.label, m.prob])
                    );
                    const c = bestByUid.get(p.match_uid);
                    const isSelected = selectedMatch?.match_uid === p.match_uid;
                    return (
                      <tr
                        key={p.match_uid}
                        onClick={() => setSelectedMatch(p)}
                        className={`cursor-pointer transition-colors ${
                          isSelected ? "bg-emerald-500/10" : "hover:bg-white/[0.03]"
                        }`}
                      >
                        <td className="px-3 py-2.5">
                          {p.is_top && (
                            <IconStarFilled className="h-3.5 w-3.5 text-amber-400" />
                          )}
                        </td>
                        <td className="px-3 py-2.5 tabular-nums text-xs text-muted-foreground">
                          {p.kickoff_local}
                        </td>
                        <td className="px-3 py-2.5 text-xs text-muted-foreground">
                          {p.league_name}
                        </td>
                        <td className="px-3 py-2.5 font-medium">
                          {p.home} v {p.away}
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums">
                          {Math.round((pm["Home win"] ?? 0) * 100)}%
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums text-muted-foreground">
                          {Math.round((pm["Draw"] ?? 0) * 100)}%
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums">
                          {Math.round((pm["Away win"] ?? 0) * 100)}%
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums">
                          {Math.round((pm["Over 2.5 goals"] ?? 0) * 100)}%
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums">
                          {Math.round((pm["BTTS Yes"] ?? 0) * 100)}%
                        </td>
                        <td className="px-3 py-2.5 text-xs font-medium text-emerald-300">
                          {c ? `${c.pick_pretty} (${Math.round(c.prob * 100)}%)` : "—"}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === "accuracy" && <AccuracyTab history={history} backtests={backtests} />}

      {tab === "system" &&
        (systemData ? (
          <SystemTab {...systemData} />
        ) : (
          <InfoNote>Loading system status from Neon PostgreSQL...</InfoNote>
        ))}
    </div>
  );
}
