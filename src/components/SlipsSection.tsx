"use client";

import { useState } from "react";
import {
  IconArrowsExchange,
  IconCheck,
  IconCopy,
  IconLock,
  IconLockOpen,
  IconRotateClockwise,
} from "@tabler/icons-react";
import type { LiveMatch, SlipTicket } from "@/lib/types";
import { pickState } from "@/lib/live";
import { StateChip } from "./Chips";

export function SlipsSection({
  tickets,
  liveByKey,
  lockedByTarget,
  bannedByTarget,
  onToggleLock,
  onBanLeg,
  onResetSlip,
}: {
  tickets: SlipTicket[];
  liveByKey: Map<string, LiveMatch>;
  lockedByTarget: Record<number, Set<string>>;
  bannedByTarget: Record<number, Set<string>>;
  onToggleLock: (target: number, legKey: string) => void;
  onBanLeg: (target: number, legKey: string) => void;
  onResetSlip: (target: number) => void;
}) {
  const [copiedTarget, setCopiedTarget] = useState<number | null>(null);

  const copyTicket = (tk: SlipTicket) => {
    const lines = tk.legs.map(
      (l) => `${l.home} v ${l.away}: ${l.pick_pretty} @${l.odds.toFixed(2)}`
    );
    lines.push(`Total odds ${tk.total_odds?.toFixed(2) ?? ""}`);
    navigator.clipboard.writeText(lines.join("\n")).catch(() => {});
    setCopiedTarget(tk.target);
    setTimeout(() => setCopiedTarget(null), 1500);
  };

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      {tickets.map((tk) => {
        const t = tk.target;
        const hasOverrides =
          (lockedByTarget[t]?.size ?? 0) > 0 || (bannedByTarget[t]?.size ?? 0) > 0;

        if (!tk.ok) {
          return (
            <div
              key={t}
              className="flex flex-col justify-between rounded-2xl border border-border bg-surface p-5"
            >
              <div>
                <div className="text-2xl font-bold tracking-tight tabular-nums text-foreground">
                  {t}
                  <span className="ml-0.5 text-sm font-normal text-muted-foreground">x slip</span>
                </div>
                <p className="mt-2 text-sm text-muted-foreground">{tk.reason}</p>
              </div>
              {hasOverrides && (
                <button
                  onClick={() => onResetSlip(t)}
                  className="mt-4 inline-flex items-center justify-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-muted-foreground hover:bg-white/5 hover:text-foreground transition-colors"
                >
                  <IconRotateClockwise className="h-3.5 w-3.5" />
                  Reset this slip
                </button>
              )}
            </div>
          );
        }

        return (
          <div
            key={t}
            className="flex flex-col rounded-2xl border border-border bg-surface p-5"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex items-baseline gap-2">
                  <span className="text-2xl font-bold tracking-tight tabular-nums text-foreground">
                    {t}
                    <span className="ml-0.5 text-sm font-normal text-muted-foreground">x slip</span>
                  </span>
                  <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-xs font-semibold tabular-nums text-emerald-300">
                    @{tk.total_odds?.toFixed(2)}
                  </span>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {tk.legs.length} legs · Win chance ~{Math.round((tk.joint_prob ?? 0) * 100)}% ·{" "}
                  {tk.basis}
                </p>
              </div>
              <button
                onClick={() => copyTicket(tk)}
                className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-white/5 hover:text-foreground transition-colors"
                title="Copy slip"
              >
                {copiedTarget === t ? (
                  <IconCheck className="h-4 w-4 text-emerald-400" />
                ) : (
                  <IconCopy className="h-4 w-4" />
                )}
              </button>
            </div>

            <div className="mt-4 flex-1 divide-y divide-border rounded-xl border border-border bg-surface-muted/60">
              {tk.legs.map((leg) => {
                const legKey = `${leg.match_uid}::${leg.label}`;
                const isLocked = lockedByTarget[t]?.has(legKey) ?? false;
                const live = liveByKey.get(`${leg.comp}|${leg.home}|${leg.away}`);
                const st = live ? pickState(leg.label, live.hg, live.ag, live.status) : "pending";

                return (
                  <div
                    key={legKey}
                    className="flex items-center justify-between gap-2 px-3.5 py-2.5"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
                        <span className="truncate">{leg.league_name}</span>
                        <span>·</span>
                        <span className="tabular-nums">{leg.time}</span>
                        {st !== "pending" && <StateChip state={st} />}
                      </div>
                      <div className="truncate text-xs font-medium text-foreground mt-0.5">
                        {leg.home} v {leg.away}
                      </div>
                      <div className="flex items-center gap-2 text-xs mt-0.5">
                        <span className="font-semibold text-emerald-300">{leg.pick_pretty}</span>
                        <span className="tabular-nums text-muted-foreground">
                          @{leg.odds.toFixed(2)} ({leg.odds_source})
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-1 shrink-0">
                      <button
                        onClick={() => onToggleLock(t, legKey)}
                        className={`rounded-md border p-1.5 transition-colors ${
                          isLocked
                            ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                            : "border-border text-muted-foreground hover:bg-white/5 hover:text-foreground"
                        }`}
                        title={
                          isLocked
                            ? "Locked: kept when the slip is rebuilt"
                            : "Lock to keep this leg"
                        }
                      >
                        {isLocked ? (
                          <IconLock className="h-3.5 w-3.5" />
                        ) : (
                          <IconLockOpen className="h-3.5 w-3.5" />
                        )}
                      </button>
                      <button
                        onClick={() => onBanLeg(t, legKey)}
                        className="rounded-md border border-border p-1.5 text-muted-foreground hover:bg-white/5 hover:text-foreground transition-colors"
                        title="Swap this leg for the next best"
                      >
                        <IconArrowsExchange className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>

            {hasOverrides && (
              <button
                onClick={() => onResetSlip(t)}
                className="mt-3 inline-flex items-center justify-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-muted-foreground hover:bg-white/5 hover:text-foreground transition-colors"
              >
                <IconRotateClockwise className="h-3.5 w-3.5" />
                Reset this slip
              </button>
            )}
          </div>
        );
      })}
    </div>
  );
}
