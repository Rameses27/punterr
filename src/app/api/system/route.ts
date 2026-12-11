import { NextResponse } from "next/server";
import { isAuthenticated } from "@/lib/auth";
import { getSystemStatus, hasDatabase } from "@/lib/db";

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
    const status = await getSystemStatus();
    return NextResponse.json({
      ...status,
      env: {
        databaseUrl: hasDatabase(),
        appPassword: Boolean(process.env.APP_PASSWORD?.trim()),
      },
    });
  } catch (err) {
    return NextResponse.json(
      { error: err instanceof Error ? err.message : "Failed to load system status" },
      { status: 500 }
    );
  }
}
