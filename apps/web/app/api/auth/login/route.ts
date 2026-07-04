import { NextRequest, NextResponse } from "next/server";

const INTERNAL_API_URL = process.env.INTERNAL_API_URL ?? "http://localhost:8001";

export async function POST(req: NextRequest) {
  const body = await req.json();

  const apiRes = await fetch(`${INTERNAL_API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!apiRes.ok) {
    const detail = await apiRes.text();
    return NextResponse.json({ detail }, { status: apiRes.status });
  }

  const data = await apiRes.json();
  const res = NextResponse.json({ ok: true });
  res.cookies.set("cr_token", data.access_token, {
    httpOnly: false,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 8,
  });
  return res;
}
