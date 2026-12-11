import crypto from "crypto";
import { cookies } from "next/headers";

const COOKIE_NAME = "fp_session";

function sign(value: string, secret: string): string {
  return crypto.createHmac("sha256", secret).update(value).digest("hex");
}

export function isPasswordProtected(): boolean {
  return Boolean(process.env.APP_PASSWORD?.trim());
}

export async function isAuthenticated(): Promise<boolean> {
  const pw = process.env.APP_PASSWORD?.trim();
  if (!pw) return true;
  const jar = await cookies();
  const token = jar.get(COOKIE_NAME)?.value;
  if (!token) return false;
  const expected = sign("authenticated", pw);
  if (token.length !== expected.length) return false;
  return crypto.timingSafeEqual(Buffer.from(token), Buffer.from(expected));
}

export function verifyPassword(input: string): string | null {
  const pw = process.env.APP_PASSWORD?.trim();
  if (!pw) return "none";
  if (input.length !== pw.length) return null;
  const ok = crypto.timingSafeEqual(Buffer.from(input), Buffer.from(pw));
  return ok ? sign("authenticated", pw) : null;
}

export const SESSION_COOKIE_NAME = COOKIE_NAME;
