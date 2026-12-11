"use client";

import { useState } from "react";
import type {
  BacktestRun,
  CompetitionCoverage,
  PredictionHistoryRow,
  ProviderState,
} from "@/lib/types";
import { Chip, InfoNote, TierChip } from "./Chips";

export function AccuracyTab({
  history,
  backtests,
}: {
  history: PredictionHistoryRow[];
  backtests: BacktestRun[];
}) {
  const [selectedDays, setSelectedDays] = useState<number>(
    backtests.find((b) => b.days === 60)?.days ?? backtests[0]?.days ?? 60
  );

  const settled = history.filter((h) => h.outcome !== "pending");
  const nonPush = settled.filter((h) => h.outcome !== "push");
  const wins = nonPush.filter((h) => h.outcome === "won" || h.outcome === "half_win");
  const safest = nonPush.filter((h) => h.tier === "Safest");
  const safestWins = safest.filter((h) => h.outcome === "won" || h.outcome === "half_win");

  const activeBt = backtests.find((b) => b.days === selectedDays) ?? backtests[0];

  return (
    <div className="space-y-8">
      <section className="space-y-4">
        <div>
          <h2 className="text-lg font-semibold">Logged picks</h2>
          <p className="text-xs text-muted-foreground">
            Top daily picks saved during sync and automatically graded once matches finish.
          </p>
        </div>

        {history.length === 0 ? (
          <InfoNote>
            No live predictions logged yet. Picks are saved each time the sync job runs for
            upcoming matches.
          </InfoNote>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-2xl border border-border bg-surface p-4">
                <div className="text-xs text-muted-foreground">Total logged</div>
                <div className="mt-1 text-2xl font-bold tabular-nums">{history.length}</div>
              </div>
              <div className="rounded-2xl border border-border bg-surface p-4">
                <div className="text-xs text-muted-foreground">Settled</div>
                <div className="mt-1 text-2xl font-bold tabular-nums">{settled.length}</div>
              </div>
              <div className="rounded-2xl border border-border bg-surface p-4">
                <div className="text-xs text-muted-foreground">Overall hit rate</div>
                <div className="mt-1 text-2xl font-bold tabular-nums text-emerald-400">
                  {nonPush.length > 0
                    ? `${Math.round((wins.length / nonPush.length) * 100)}%`
                    : "—"}
                </div>
              </div>
              <div className="rounded-2xl border border-border bg-surface p-4">
                <div className="text-xs text-muted-foreground">Safest-tier hit rate</div>
                <div className="mt-1 text-2xl font-bold tabular-nums text-sky-400">
                  {safest.length > 0
                    ? `${Math.round((safestWins.length / safest.length) * 100)}%`
                    : "—"}
                </div>
              </div>
            </div>

            <div className="overflow-x-auto rounded-2xl border border-border bg-surface">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-border bg-surface-muted text-xs uppercase tracking-wider text-muted-foreground">
                  <tr>
                    <th className="px-4 py-2.5">Date</th>
                    <th className="px-4 py-2.5">Comp</th>
                    <th className="px-4 py-2.5">Match</th>
                    <th className="px-4 py-2.5">Pick</th>
                    <th className="px-4 py-2.5 text-right">Prob</th>
                    <th className="px-4 py-2.5 text-right">Conf</th>
                    <th className="px-4 py-2.5">Tier</th>
                    <th className="px-4 py-2.5">Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {history.slice(0, 60).map((h) => (
                    <tr key={`${h.match_uid}-${h.market}`} className="hover:bg-white/[0.02]">
                      <td className="px-4 py-2.5 text-xs tabular-nums text-muted-foreground">
                        {h.match_date.slice(0, 10)}
                      </td>
                      <td className="px-4 py-2.5 text-xs">{h.comp}</td>
                      <td className="px-4 py-2.5 font-medium">
                        {h.home} v {h.away}
                      </td>
                      <td className="px-4 py-2.5 text-slate-300">{h.pick_label}</td>
                      <td className="px-4 py-2.5 text-right tabular-nums">
                        {Math.round(h.prob * 100)}%
                      </td>
                      <td className="px-4 py-2.5 text-right tabular-nums">
                        {Math.round(h.conf * 100)}%
                      </td>
                      <td className="px-4 py-2.5">
                        <TierChip tier={h.tier} />
                      </td>
                      <td className="px-4 py-2.5">
                        <Chip
                          variant={
                            h.outcome === "won" || h.outcome === "half_win"
                              ? "good"
                              : h.outcome === "lost" || h.outcome === "half_loss"
                                ? "bad"
                                : h.outcome === "push"
                                  ? "lower"
                                  : "league"
                          }
                        >
                          {h.outcome}
                        </Chip>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>

      <section className="space-y-4 border-t border-border pt-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold">Historical check</h2>
            <p className="text-xs text-muted-foreground">
              Refits the model on older data, predicts recent matches, and checks calibration.
            </p>
          </div>
          {backtests.length > 0 && (
            <div className="flex gap-1.5">
              {backtests.map((b) => (
                <button
                  key={b.days}
                  onClick={() => setSelectedDays(b.days)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                    activeBt?.days === b.days
                      ? "bg-foreground text-background"
                      : "border border-border bg-surface text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {b.days}d
                </button>
              ))}
            </div>
          )}
        </div>

        {!activeBt ? (
          <InfoNote>No precomputed backtest runs found yet. Run the sync job to populate.</InfoNote>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-2xl border border-border bg-surface p-4">
                <div className="text-xs text-muted-foreground">Matches tested</div>
                <div className="mt-1 text-2xl font-bold tabular-nums">{activeBt.n_matches}</div>
              </div>
              <div className="rounded-2xl border border-border bg-surface p-4">
                <div className="text-xs text-muted-foreground">Result right (1X2)</div>
                <div className="mt-1 text-2xl font-bold tabular-nums">
                  {Math.round(activeBt.acc_1x2 * 100)}%
                </div>
              </div>
              <div className="rounded-2xl border border-border bg-surface p-4">
                <div className="text-xs text-muted-foreground">Over/Under 2.5 right</div>
                <div className="mt-1 text-2xl font-bold tabular-nums">
                  {Math.round(activeBt.acc_o25 * 100)}%
                </div>
              </div>
              <div className="rounded-2xl border border-border bg-surface p-4">
                <div className="text-xs text-muted-foreground">BTTS right</div>
                <div className="mt-1 text-2xl font-bold tabular-nums">
                  {Math.round(activeBt.acc_btts * 100)}%
                </div>
              </div>
            </div>

            {activeBt.calib.length > 0 && (
              <div className="overflow-x-auto rounded-2xl border border-border bg-surface">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-border bg-surface-muted text-xs uppercase tracking-wider text-muted-foreground">
                    <tr>
                      <th className="px-4 py-2.5">Band</th>
                      <th className="px-4 py-2.5 text-right">Model said</th>
                      <th className="px-4 py-2.5 text-right">Actually won</th>
                      <th className="px-4 py-2.5 text-right">Count</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {activeBt.calib.map((row, idx) => (
                      <tr key={idx} className="hover:bg-white/[0.02]">
                        <td className="px-4 py-2.5 font-medium">{row.Band ?? `Band ${idx + 1}`}</td>
                        <td className="px-4 py-2.5 text-right tabular-nums">
                          {Math.round(row.Avg_probability * 100)}%
                        </td>
                        <td className="px-4 py-2.5 text-right tabular-nums text-emerald-400">
                          {Math.round(row.Actually_won * 100)}%
                        </td>
                        <td className="px-4 py-2.5 text-right tabular-nums text-muted-foreground">
                          {row.Count ?? "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
}

export function SystemTab({
  totalMatches,
  lastSyncHours,
  coverage,
  providerStates,
  env,
}: {
  totalMatches: number;
  lastSyncHours: number | null;
  coverage: CompetitionCoverage[];
  providerStates: ProviderState[];
  env: { databaseUrl: boolean; appPassword: boolean };
}) {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-2xl border border-border bg-surface p-4">
          <div className="text-xs text-muted-foreground">Database</div>
          <div className="mt-1 text-lg font-semibold">Neon PostgreSQL</div>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-4">
          <div className="text-xs text-muted-foreground">Stored matches</div>
          <div className="mt-1 text-2xl font-bold tabular-nums">
            {totalMatches.toLocaleString()}
          </div>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-4">
          <div className="text-xs text-muted-foreground">Last sync</div>
          <div className="mt-1 text-2xl font-bold tabular-nums">
            {lastSyncHours !== null ? `${lastSyncHours.toFixed(1)}h ago` : "Not synced yet"}
          </div>
        </div>
      </div>

      <div className="rounded-2xl border border-border bg-surface p-4">
        <h3 className="text-sm font-semibold mb-3">Runtime Configuration</h3>
        <div className="flex flex-wrap gap-2 text-xs">
          <Chip variant={env.databaseUrl ? "good" : "bad"}>
            DATABASE_URL: {env.databaseUrl ? "Configured" : "Missing"}
          </Chip>
          <Chip variant="good">ESPN Live Feed: Enabled</Chip>
          <Chip variant={env.appPassword ? "good" : "league"}>
            APP_PASSWORD: {env.appPassword ? "Protected" : "Public"}
          </Chip>
          <Chip variant="lower">Sync Engine: GitHub Actions → Neon</Chip>
        </div>
      </div>

      {providerStates.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-sm font-semibold">Provider circuit breakers</h3>
          <div className="overflow-x-auto rounded-2xl border border-border bg-surface">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-border bg-surface-muted text-xs uppercase tracking-wider text-muted-foreground">
                <tr>
                  <th className="px-4 py-2.5">Provider</th>
                  <th className="px-4 py-2.5">Cooldown until</th>
                  <th className="px-4 py-2.5">Last error</th>
                  <th className="px-4 py-2.5">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {providerStates.map((s) => (
                  <tr key={s.provider}>
                    <td className="px-4 py-2.5 font-medium">{s.provider}</td>
                    <td className="px-4 py-2.5 text-xs tabular-nums">
                      {s.cooldown_until ?? "—"}
                    </td>
                    <td className="px-4 py-2.5 text-xs text-muted-foreground">
                      {s.last_error ?? "—"}
                    </td>
                    <td className="px-4 py-2.5 text-xs tabular-nums text-muted-foreground">
                      {s.updated_at.slice(0, 19).replace("T", " ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="space-y-2">
        <h3 className="text-sm font-semibold">Competition coverage</h3>
        <div className="overflow-x-auto rounded-2xl border border-border bg-surface">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-border bg-surface-muted text-xs uppercase tracking-wider text-muted-foreground">
              <tr>
                <th className="px-4 py-2.5">Group</th>
                <th className="px-4 py-2.5">Competition</th>
                <th className="px-4 py-2.5 text-right">Finished</th>
                <th className="px-4 py-2.5">Newest result</th>
                <th className="px-4 py-2.5 text-right">Upcoming</th>
                <th className="px-4 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {coverage.map((c) => (
                <tr key={c.comp} className="hover:bg-white/[0.02]">
                  <td className="px-4 py-2 text-xs text-muted-foreground">{c.group}</td>
                  <td className="px-4 py-2 font-medium">{c.name}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{c.finished}</td>
                  <td className="px-4 py-2 text-xs tabular-nums text-muted-foreground">
                    {c.last_finished ?? "—"}
                  </td>
                  <td className="px-4 py-2 text-right tabular-nums">{c.upcoming}</td>
                  <td className="px-4 py-2">
                    <Chip
                      variant={
                        c.status === "OK"
                          ? "good"
                          : c.status === "Thin"
                            ? "warn"
                            : "league"
                      }
                    >
                      {c.status}
                    </Chip>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
