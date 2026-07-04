import { NextRequest, NextResponse } from "next/server";

// Nome do arquivo/funcao segue a convencao "Proxy" (renomeada de "Middleware"
// nesta versao do Next.js).
export function proxy(req: NextRequest) {
  const token = req.cookies.get("cr_token")?.value;
  if (!token) {
    const loginUrl = new URL("/login", req.url);
    return NextResponse.redirect(loginUrl);
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*", "/upload/:path*", "/calls/:path*"],
};
