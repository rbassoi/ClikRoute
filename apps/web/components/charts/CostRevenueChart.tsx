"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatCurrency } from "@/lib/format";

export function CostRevenueChart({
  cost,
  revenue,
  profit,
}: {
  cost: number;
  revenue: number;
  profit: number;
}) {
  const data = [
    { name: "Custo", value: cost, fill: "#f43f5e" },
    { name: "Receita", value: revenue, fill: "#6366f1" },
    { name: "Lucro liquido", value: profit, fill: profit >= 0 ? "#10b981" : "#f43f5e" },
  ];

  return (
    <div className="surface-card p-4">
      <h2 className="section-title mb-3 px-1">Custo x Receita x Lucro</h2>
      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }} barCategoryGap="30%">
            <CartesianGrid strokeDasharray="3 3" vertical={false} className="stroke-zinc-200 dark:stroke-zinc-800" />
            <XAxis
              dataKey="name"
              tick={{ fontSize: 12, fill: "currentColor" }}
              className="text-zinc-500 dark:text-zinc-400"
              tickLine={false}
            />
            <YAxis
              tick={{ fontSize: 12, fill: "currentColor" }}
              className="text-zinc-500 dark:text-zinc-400"
              width={70}
              tickFormatter={(v) => formatCurrency(v)}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              formatter={(v) => formatCurrency(Number(v ?? 0))}
              contentStyle={{
                borderRadius: 12,
                border: "1px solid rgba(161,161,170,0.25)",
                boxShadow: "0 8px 24px -8px rgba(24,24,27,0.25)",
                fontSize: 13,
              }}
              cursor={{ fill: "rgba(99,102,241,0.06)" }}
            />
            <Bar dataKey="value" radius={[6, 6, 0, 0]} maxBarSize={64}>
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.fill} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
