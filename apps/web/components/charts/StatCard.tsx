import type { LucideIcon } from "lucide-react";
import { Minus, TrendingDown, TrendingUp } from "lucide-react";
import { formatCompactPercent } from "@/lib/format";

export function StatCard({
  label,
  value,
  icon: Icon,
  tone = "neutral",
  trend,
}: {
  label: string;
  value: string;
  icon?: LucideIcon;
  tone?: "neutral" | "positive" | "negative";
  /** Variacao percentual real vs. o periodo anterior (undefined = sem dado comparavel ainda) */
  trend?: number;
}) {
  const toneClass =
    tone === "positive"
      ? "text-emerald-600 dark:text-emerald-400"
      : tone === "negative"
        ? "text-red-600 dark:text-red-400"
        : "text-zinc-900 dark:text-zinc-50";

  const chipClass =
    tone === "positive"
      ? "icon-chip-emerald"
      : tone === "negative"
        ? "icon-chip-red"
        : "icon-chip-indigo";

  return (
    <div className="surface-card surface-card-hover relative overflow-hidden p-4 sm:p-5">
      <div
        className={`pointer-events-none absolute -right-6 -top-8 h-24 w-24 rounded-full blur-2xl ${
          tone === "positive"
            ? "bg-emerald-400/10"
            : tone === "negative"
              ? "bg-red-400/10"
              : "bg-indigo-400/10"
        }`}
      />
      <div className="relative flex items-start justify-between">
        <p className="text-xs font-medium uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
          {label}
        </p>
        {Icon && (
          <span className={`icon-chip-sm ${chipClass}`}>
            <Icon className="h-4 w-4" />
          </span>
        )}
      </div>
      <p
        className={`font-display tabular relative mt-2.5 break-words text-xl font-bold tracking-tight sm:text-2xl ${toneClass}`}
      >
        {value}
      </p>
      {trend !== undefined && (
        <p
          className={`relative mt-2 flex w-fit max-w-full items-center gap-1 rounded-md px-1.5 py-0.5 text-xs font-medium ${
            trend > 0
              ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-400"
              : trend < 0
                ? "bg-red-50 text-red-700 dark:bg-red-500/10 dark:text-red-400"
                : "bg-zinc-100 text-zinc-400 dark:bg-zinc-800"
          }`}
        >
          {trend > 0 ? (
            <TrendingUp className="h-3.5 w-3.5 shrink-0" />
          ) : trend < 0 ? (
            <TrendingDown className="h-3.5 w-3.5 shrink-0" />
          ) : (
            <Minus className="h-3.5 w-3.5 shrink-0" />
          )}
          <span>{formatCompactPercent(trend)} vs. ontem</span>
        </p>
      )}
    </div>
  );
}
