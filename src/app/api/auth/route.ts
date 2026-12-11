import { NextRequest, NextResponse } from "next/server";
import {
  isAuthenticated,
  isPasswordProtected,
  SESSION_COOKIE_NAME,
  verifyPassword,
} from "@/lib/auth";

export async function GET() {
  const protectedMode = isPasswordProtected();
  const authenticated = await isAuthenticated();
  return NextResponse.json({ protected: protectedMode, authenticated });
}

export async function POST(req: NextRequest) {
  if (!isPasswordProtected()) {
    return NextResponse.json({ ok: true });
  }
  const body = await req.json().catch(() => ({}));
  const password = typeof body?.password === "string" ? body.password : "";
  const token = verifyPassword(password);
  if (!token) {
    return NextResponse.json({ ok: false, error: "Wrong password." }, { status: 401 });
  }
  const res = NextResponse.json({ ok: true });
  res.cookies.set(SESSION_COOKIE_NAME, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 60 * 60 * 24 * 14,
  });
  return res;
}
