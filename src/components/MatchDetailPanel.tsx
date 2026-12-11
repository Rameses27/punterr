"use client";

import { useState } from "react";
import { IconX } from "@tabler/icons-react";
import type { MatchPrediction, MarketProb } from "@/lib/types";
import { AgreeChip, Chip } from "./Chips";

const SUBTABS = [
  "Result",
  "Goals",
  "Asian handicap",
  "Clean sheets",
  "Correct score",
] as const;

type SubTab = (typeof SUBTABS)[number];

const GROUP_MAP: Record<Exclude<SubTab, "Asian handicap" | "Correct score">, string[]> = {
  Result: ["Result", "Double chance", "Draw no bet"],
  Goals: ["Total goals", "BTTS", "Team goals", "Goal ranges"],
  "Clean sheets": ["Handicap", "Clean sheet"],
};

function MarketTable({ rows }: { rows: MarketProb[] }) {
  const hasAnyOdds = rows.some((r) => r.best_odds !== null);
  return (
    <div className="overflow-x-auto rounded-xl border border-border">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-border bg-surface-muted text-xs uppercase tracking-wider text-muted-foreground">
          <tr>
            <th className="px-4 py-2.5">Market</th>
            <th className="px-4 py-2.5 w-48">Probability</th>
            <th className="px-4 py-2.5 text-right">Fair odds</th>
            {hasAnyOdds && <th className="px-4 py-2.5 text-right">Best price</th>}
            {hasAnyOdds && <th className="px-4 py-2.5 text-right">Edge</th>}
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {rows.map((r) => (
            <tr key={r.label} className="hover:bg-white/[0.02] transition-colors">
              <td className="px-4 py-2.5 font-medium text-foreground">{r.pretty}</td>
              <td className="px-4 py-2.5">
                <div className="flex items-center gap-2.5">
                  <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/10">
                    <div
                      className="h-full rounded-full bg-emerald-400"
                      style={{ width: `${Math.min(100, Math.round(r.prob * 100))}%` }}
                    />
                  </div>
                  <span className="w-10 text-right tabular-nums text-xs text-slate-300">
                    {Math.round(r.prob * 100)}%
                  </span>
                </div>
              </td>
              <td className="px-4 py-2.5 text-right tabular-nums text-muted-foreground">
                {r.fair_odds ? r.fair_odds.toFixed(2) : "—"}
              </td>
              {hasAnyOdds && (
                <td className="px-4 py-2.5 text-right tabular-nums text-slate-200">
                  {r.best_odds ? r.best_odds.toFixed(2) : "—"}
                </td>
              )}
              {hasAnyOdds && (
                <td
                  className={`px-4 py-2.5 text-right tabular-nums font-medium ${
                    r.edge !== null && r.edge > 0.05
                      ? "text-emerald-400"
                      : r.edge !== null && r.edge < 0
                        ? "text-rose-400"
                        : "text-muted-foreground"
                  }`}
                >
                  {r.edge !== null
                    ? `${r.edge >= 0 ? "+" : ""}${Math.round(r.edge * 100)}%`
                    : "—"}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function MatchDetailPanel({
  match,
  onClose,
}: {
  match: MatchPrediction;
  onClose: () => void;
}) {
  const [subTab, setSubTab] = useState<SubTab>("Result");

  return (
    <div className="rounded-2xl border border-border-strong bg-surface p-5 shadow-2xl">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Chip>{match.league_name}</Chip>
            <Chip variant="lower">
              xG {match.lh.toFixed(2)} – {match.la.toFixed(2)}
            </Chip>
            <AgreeChip agree={match.agree} />
            {match.flags.map((f) => (
              <Chip key={f} variant="warn">
                {f}
              </Chip>
            ))}
          </div>
          <h3 className="mt-2.5 text-xl font-semibold tracking-tight text-foreground">
            {match.home} <span className="text-muted-foreground font-normal">v</span> {match.away}
          </h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Kickoff {match.kickoff_local} (WAT) · Recent sample: {match.n_recent} matches
          </p>
        </div>
        <button
          onClick={onClose}
          className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-white/5 hover:text-foreground transition-colors"
          aria-label="Close match details"
        >
          <IconX className="h-4 w-4" />
        </button>
      </div>

      <div className="mt-4 flex flex-wrap gap-1.5 border-b border-border pb-3">
        {SUBTABS.map((t) => (
          <button
            key={t}
            onClick={() => setSubTab(t)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
              subTab === t
                ? "bg-foreground text-background"
                : "bg-surface-muted text-muted-foreground hover:text-foreground"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      <div className="mt-4">
        {subTab === "Asian handicap" ? (
          <div className="overflow-x-auto rounded-xl border border-border">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-border bg-surface-muted text-xs uppercase tracking-wider text-muted-foreground">
                <tr>
                  <th className="px-4 py-2.5">Line</th>
                  <th className="px-4 py-2.5 w-44">Fair cover</th>
                  <th className="px-4 py-2.5 text-right">Win</th>
                  <th className="px-4 py-2.5 text-right">Half win</th>
                  <th className="px-4 py-2.5 text-right">Refund</th>
                  <th className="px-4 py-2.5 text-right">Fair odds</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {match.ah.map((a) => (
                  <tr key={a.raw_label} className="hover:bg-white/[0.02]">
                    <td className="px-4 py-2.5 font-medium">{a.label}</td>
                    <td className="px-4 py-2.5">
                      <div className="flex items-center gap-2">
                        <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/10">
                          <div
                            className="h-full rounded-full bg-sky-400"
                            style={{ width: `${Math.min(100, Math.round(a.fair_prob * 100))}%` }}
                          />
                        </div>
                        <span className="w-10 text-right tabular-nums text-xs">
                          {Math.round(a.fair_prob * 100)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{Math.round(a.win * 100)}%</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">
                      {Math.round(a.half_win * 100)}%
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{Math.round(a.push * 100)}%</td>
                    <td className="px-4 py-2.5 text-right tabular-nums text-muted-foreground">
                      {a.fair_odds ? a.fair_odds.toFixed(2) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : subTab === "Correct score" ? (
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
            {match.scores.map((s) => (
              <div
                key={s.score}
                className="flex items-center justify-between rounded-xl border border-border bg-surface-muted px-4 py-3"
              >
                <span className="font-mono text-base font-semibold text-foreground">{s.score}</span>
                <span className="tabular-nums text-sm font-medium text-emerald-400">
                  {(s.prob * 100).toFixed(1)}%
                </span>
              </div>
            ))}
          </div>
        ) : (
          <MarketTable
            rows={match.markets.filter((m) =>
              GROUP_MAP[subTab].includes(m.group)
            )}
          />
        )}
      </div>
    </div>
  );
}
