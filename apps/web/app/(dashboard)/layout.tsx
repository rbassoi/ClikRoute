"use client";

import { Menu, X } from "lucide-react";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Sidebar } from "@/components/layout/Sidebar";
import { ThemeToggle } from "@/components/layout/ThemeToggle";
import { NAV_ITEMS } from "@/lib/nav";

const COLLAPSE_KEY = "cr_sidebar_collapsed";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  // Lazy initializer roda durante a hidratacao no cliente (window ja existe
  // nesse momento), evitando o antipadrao de setState dentro de useEffect.
  const [collapsed, setCollapsed] = useState(
    () => typeof window !== "undefined" && window.localStorage.getItem(COLLAPSE_KEY) === "1"
  );
  const [mobileOpen, setMobileOpen] = useState(false);
  // Fecha o drawer mobile quando a rota muda, ajustando o estado durante a
  // renderizacao (em vez de um efeito) — padrao recomendado pelo React para
  // "resetar estado quando um valor muda", evita o encadeamento de renders
  // que um setState dentro de useEffect provocaria.
  const [prevPathname, setPrevPathname] = useState(pathname);
  if (pathname !== prevPathname) {
    setPrevPathname(pathname);
    setMobileOpen(false);
  }

  function toggleCollapse() {
    setCollapsed((prev) => {
      const next = !prev;
      window.localStorage.setItem(COLLAPSE_KEY, next ? "1" : "0");
      return next;
    });
  }

  const pageTitle = NAV_ITEMS.find((item) => pathname?.startsWith(item.href))?.label ?? "ClikMatch";

  return (
    <div className="app-mesh-bg flex min-h-screen bg-zinc-50 dark:bg-zinc-950">
      {/* Sidebar desktop */}
      <aside
        className={`sticky top-0 hidden h-screen shrink-0 border-r border-zinc-200/80 bg-white transition-[width] duration-200 dark:border-zinc-800 dark:bg-zinc-900 lg:block ${
          collapsed ? "w-[68px]" : "w-64"
        }`}
      >
        <Sidebar collapsed={collapsed} onToggleCollapse={toggleCollapse} />
      </aside>

      {/* Drawer mobile */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="absolute inset-0 bg-zinc-950/50 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative flex h-full w-72 max-w-[80vw] flex-col bg-white shadow-2xl dark:bg-zinc-900">
            <button
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 flex h-8 w-8 items-center justify-center rounded-lg text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-800"
            >
              <X className="h-5 w-5" />
            </button>
            <Sidebar collapsed={false} onNavigate={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-zinc-200/80 bg-white/75 px-4 py-3 backdrop-blur-md dark:border-zinc-800 dark:bg-zinc-900/75 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="flex h-9 w-9 items-center justify-center rounded-lg text-zinc-500 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="font-display text-base font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
              {pageTitle}
            </h1>
          </div>
          <ThemeToggle />
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 lg:px-8 lg:py-8">{children}</main>
      </div>
    </div>
  );
}
