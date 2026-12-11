"use client";

import { useState } from "react";
import { IconPin, IconPinFilled, IconRefresh } from "@tabler/icons-react";
import type { LiveMatch } from "@/lib/types";
import { pickState } from "@/lib/live";
import { Chip, InfoNote, StateChip } from "./Chips";

export function LiveTab({
  rows,
  notes,
  fetchedAt,
  refreshSeconds,
  picksMap,
  pins,
  onTogglePin,
  onManualRefresh,
}: {
  rows: LiveMatch[];
  notes: string[];
  fetchedAt: string | null;
  refreshSeconds: number;
  picksMap: Map<string, Array<{ text: string; label: string }>>;
  pins: Set<string>;
  onTogglePin: (matchLabel: string) => void;
  onManualRefresh: () => void;
}) {
  const [onlyPins, setOnlyPins] = useState(false);

  const sorted = [...rows].sort((a, b) => {
    const aPinned = pins.has(`${a.home} v ${a.away}`) ? 0 : 1;
    const bPinned = pins.has(`${b.home} v ${b.away}`) ? 0 : 1;
    if (aPinned !== bPinned) return aPinned - bPinned;
    if (a.league !== b.league) return a.league.localeCompare(b.league);
    return a.date.localeCompare(b.date);
  });

  const liveCount = sorted.filter((r) => r.status === "IN_PLAY").length;
  const timedCount = sorted.filter((r) => r.status === "TIMED").length;
  const finCount = sorted.filter((r) => r.status === "FINISHED").length;

  const sections: Array<{ title: string; status: string }> = [
    { title: "Live now", status: "IN_PLAY" },
    { title: "Finished today", status: "FINISHED" },
    { title: "Coming up", status: "TIMED" },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-2xl border border-border bg-surface p-4">
          <div className="text-xs text-muted-foreground">Live now</div>
          <div className="mt-1 text-2xl font-bold tabular-nums text-emerald-400">{liveCount}</div>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-4">
          <div className="text-xs text-muted-foreground">Upcoming</div>
          <div className="mt-1 text-2xl font-bold tabular-nums">{timedCount}</div>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-4">
          <div className="text-xs text-muted-foreground">Finished</div>
          <div className="mt-1 text-2xl font-bold tabular-nums">{finCount}</div>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-4 flex items-center justify-between">
          <div>
            <div className="text-xs text-muted-foreground">Auto-refresh ({refreshSeconds}s)</div>
            <div className="mt-1 text-sm font-medium tabular-nums">
              {fetchedAt ? new Date(fetchedAt).toLocaleTimeString() : "—"}
            </div>
          </div>
          <button
            onClick={onManualRefresh}
            className="rounded-lg border border-border p-2 text-muted-foreground hover:bg-white/5 hover:text-foreground transition-colors"
            title="Refresh live scores"
          >
            <IconRefresh className="h-4 w-4" />
          </button>
        </div>
      </div>

      {pins.size > 0 && (
        <div className="flex items-center justify-between rounded-xl border border-border bg-surface px-4 py-2.5">
          <span className="text-xs text-muted-foreground">
            Following {pins.size} match{pins.size === 1 ? "" : "es"} (pinned to top)
          </span>
          <label className="flex items-center gap-2 text-xs font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={onlyPins}
              onChange={(e) => setOnlyPins(e.target.checked)}
              className="rounded border-border accent-emerald-500"
            />
            Only followed matches
          </label>
        </div>
      )}

      {notes.length > 0 && (
        <div className="text-xs text-muted-foreground space-y-0.5">
          {notes.slice(0, 3).map((n, idx) => (
            <div key={idx}>ESPN: {n}</div>
          ))}
        </div>
      )}

      {rows.length === 0 ? (
        <InfoNote>
          No live or scheduled ESPN scoreboard matches returned for this date and selection.
        </InfoNote>
      ) : (
        sections.map(({ title, status }) => {
          const part = sorted.filter(
            (r) =>
              r.status === status &&
              (!onlyPins || pins.has(`${r.home} v ${r.away}`))
          );
          if (part.length === 0) return null;

          return (
            <div key={status} className="space-y-3">
              <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
                {title} ({part.length})
              </h3>
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {part.map((m) => {
                  const matchLabel = `${m.home} v ${m.away}`;
                  const isPinned = pins.has(matchLabel);
                  const mine =
                    picksMap.get(`${m.comp}|${m.home}|${m.away}`) ?? [];
                  const scoreStr =
                    m.hg !== null && m.ag !== null ? `${m.hg} – ${m.ag}` : m.time_local;

                  return (
                    <div
                      key={`${m.comp}|${m.home}|${m.away}|${m.date}`}
                      className="rounded-2xl border border-border bg-surface p-4"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <Chip>{m.league}</Chip>
                          {m.status === "IN_PLAY" ? (
                            <Chip variant="live">{m.minute || "LIVE"}</Chip>
                          ) : m.status === "FINISHED" ? (
                            <Chip variant="league">{m.minute || "FT"}</Chip>
                          ) : (
                            <span className="text-xs tabular-nums text-muted-foreground">
                              {m.time_local}
                            </span>
                          )}
                        </div>
                        <button
                          onClick={() => onTogglePin(matchLabel)}
                          className={`rounded-lg p-1 transition-colors ${
                            isPinned
                              ? "text-emerald-400 hover:bg-emerald-500/10"
                              : "text-muted-foreground hover:bg-white/5 hover:text-foreground"
                          }`}
                          title={isPinned ? "Unfollow match" : "Follow match"}
                        >
                          {isPinned ? (
                            <IconPinFilled className="h-4 w-4" />
                          ) : (
                            <IconPin className="h-4 w-4" />
                          )}
                        </button>
                      </div>

                      <div className="mt-3 flex items-center justify-between gap-3">
                        <span className="flex-1 text-right text-sm font-semibold text-foreground truncate">
                          {m.home}
                        </span>
                        <span className="rounded-lg border border-border bg-surface-muted px-3 py-1 font-mono text-sm font-bold tabular-nums text-foreground">
                          {scoreStr}
                        </span>
                        <span className="flex-1 text-left text-sm font-semibold text-foreground truncate">
                          {m.away}
                        </span>
                      </div>

                      {m.events.length > 0 && (
                        <div className="mt-3 flex flex-wrap gap-1.5 text-[11px] text-muted-foreground">
                          {m.events.slice(-6).map((ev, i) => (
                            <span
                              key={i}
                              className="rounded-md border border-border bg-surface-muted px-2 py-0.5"
                            >
                              {ev.kind === "goal" ? "⚽" : "🟥"} {ev.min}{" "}
                              {ev.text || (ev.team === "home" ? m.home : m.away)}
                            </span>
                          ))}
                        </div>
                      )}

                      {mine.length > 0 && (
                        <div className="mt-3 flex flex-wrap gap-1.5 border-t border-border pt-2.5">
                          {mine.slice(0, 4).map((pk, idx) => {
                            const st = pickState(pk.label, m.hg, m.ag, m.status);
                            return (
                              <div key={idx} className="flex items-center gap-1.5 text-xs">
                                <span className="text-slate-300">{pk.text}</span>
                                <StateChip state={st} />
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })
      )}
    </div>
  );
}
