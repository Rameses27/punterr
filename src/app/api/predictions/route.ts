import { NextRequest, NextResponse } from "next/server";
import { isAuthenticated } from "@/lib/auth";
import { todayInLagos } from "@/lib/config";
import { getAvailableDates, getPredictionsForDate, hasDatabase } from "@/lib/db";

export const dynamic = "force-dynamic";

export async function GET(req: NextRequest) {
  if (!(await isAuthenticated())) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  if (!hasDatabase()) {
    return NextResponse.json(
      { error: "DATABASE_URL is not configured." },
      { status: 500 }
    );
  }

  const date = req.nextUrl.searchParams.get("date") || todayInLagos();
  try {
    const [predictions, availableDates] = await Promise.all([
      getPredictionsForDate(date),
      getAvailableDates(),
    ]);
    return NextResponse.json({
      date,
      availableDates,
      predictions,
    });
  } catch (err) {
    return NextResponse.json(
      { error: err instanceof Error ? err.message : "Failed to load predictions" },
      { status: 500 }
    );
  }
}
