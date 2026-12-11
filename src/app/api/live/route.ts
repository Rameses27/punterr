import { NextRequest, NextResponse } from "next/server";
import { isAuthenticated } from "@/lib/auth";
import { todayInLagos, TZ } from "@/lib/config";
import { fetchBoard, windowForDay } from "@/lib/live";

export const dynamic = "force-dynamic";

export async function GET(req: NextRequest) {
  if (!(await isAuthenticated())) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const date = req.nextUrl.searchParams.get("date") || todayInLagos();
  const compsParam = req.nextUrl.searchParams.get("comps") || "";
  const comps = compsParam
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  if (comps.length === 0) {
    return NextResponse.json({ date, rows: [], notes: [] });
  }

  const [d0, d1] = windowForDay(date);
  const { rows, notes } = await fetchBoard(comps, d0, d1);

  const filtered = rows.filter((r) => {
    const localDay = new Intl.DateTimeFormat("en-CA", {
      timeZone: TZ,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(new Date(r.date));
    return localDay === date;
  });

  return NextResponse.json({
    date,
    rows: filtered,
    notes,
    fetchedAt: new Date().toISOString(),
  });
}
