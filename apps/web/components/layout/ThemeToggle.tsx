"use client";

import { Moon, Sun } from "lucide-react";
import { useState } from "react";
import { applyTheme, getEffectiveTheme, type Theme } from "@/lib/theme";

export function ThemeToggle() {
  // Lazy initializer roda no cliente durante a hidratacao (o script inline no
  // <head> ja aplicou a classe .dark antes disso, entao nao ha flash).
  const [theme, setTheme] = useState<Theme>(() =>
    typeof document !== "undefined" ? getEffectiveTheme() : "light"
  );

  function toggle() {
    const next: Theme = theme === "dark" ? "light" : "dark";
    applyTheme(next);
    setTheme(next);
  }

  return (
    <button
      onClick={toggle}
      aria-label={theme === "dark" ? "Ativar tema claro" : "Ativar tema escuro"}
      title={theme === "dark" ? "Ativar tema claro" : "Ativar tema escuro"}
      className="flex h-9 w-9 items-center justify-center rounded-lg text-zinc-500 transition-colors hover:bg-amber-50 hover:text-amber-600 dark:text-zinc-400 dark:hover:bg-indigo-500/10 dark:hover:text-indigo-300"
    >
      {theme === "dark" ? <Sun className="h-[18px] w-[18px]" /> : <Moon className="h-[18px] w-[18px]" />}
    </button>
  );
}
