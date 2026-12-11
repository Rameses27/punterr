import { NextResponse } from "next/server";
import { isAuthenticated } from "@/lib/auth";
import { getBacktestRuns, getPredictionHistory, hasDatabase } from "@/lib/db";

export const dynamic = "force-dynamic";

export async function GET() {
  if (!(await isAuthenticated())) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  if (!hasDatabase()) {
    return NextResponse.json(
      { error: "DATABASE_URL is not configured." },
      { status: 500 }
    );
  }

  try {
    const [history, backtests] = await Promise.all([
      getPredictionHistory(200),
      getBacktestRuns(),
    ]);
    return NextResponse.json({ history, backtests });
  } catch (err) {
    return NextResponse.json(
      { error: err instanceof Error ? err.message : "Failed to load accuracy data" },
      { status: 500 }
    );
  }
}
