import type { ReactNode } from "react";
import type { PickLiveState } from "@/lib/types";

export function Chip({
  children,
  variant = "league",
}: {
  children: ReactNode;
  variant?: "league" | "lower" | "warn" | "good" | "bad" | "live";
}) {
  const styles: Record<string, string> = {
    league: "border-white/10 bg-white/5 text-slate-300",
    lower: "border-sky-500/25 bg-sky-500/10 text-sky-300",
    warn: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    good: "border-emerald-500/30 bg-emerald-500/12 text-emerald-300",
    bad: "border-rose-500/30 bg-rose-500/12 text-rose-300",
    live: "border-emerald-400/40 bg-emerald-500/20 text-emerald-200 animate-pulse",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-wide ${styles[variant]}`}
    >
      {children}
    </span>
  );
}

export function TierChip({ tier }: { tier: string | null }) {
  if (!tier) return null;
  if (tier === "Safest") return <Chip variant="good">Safest</Chip>;
  if (tier === "Strong") return <Chip variant="lower">Strong</Chip>;
  return <Chip variant="league">{tier}</Chip>;
}

export function AgreeChip({ agree }: { agree: string }) {
  if (agree === "Agree") return <Chip variant="good">Models agree</Chip>;
  if (agree === "Split") return <Chip variant="warn">Models split</Chip>;
  return <Chip variant="league">{agree}</Chip>;
}

export function StateChip({ state }: { state?: PickLiveState | string | null }) {
  if (!state || state === "pending") return null;
  const map: Record<string, { text: string; variant: "good" | "bad" | "lower" | "warn" }> = {
    won: { text: "Won", variant: "good" },
    winning: { text: "Winning", variant: "good" },
    lost: { text: "Lost", variant: "bad" },
    losing: { text: "Losing", variant: "warn" },
    push: { text: "Push", variant: "lower" },
  };
  const item = map[state];
  if (!item) return null;
  return <Chip variant={item.variant}>{item.text}</Chip>;
}

export function InfoNote({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-xl border border-border bg-surface px-4 py-3 text-sm text-muted-foreground">
      {children}
    </div>
  );
}
