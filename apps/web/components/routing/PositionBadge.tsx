import { Ban, Shuffle } from "lucide-react";
import { RoutingPosition } from "@/lib/types";

type Carrier = { id: string; name: string };
type Table = { id: string; name: string };

export function PositionBadge({
  position,
  carriers,
  tables,
}: {
  position: RoutingPosition;
  carriers: Carrier[];
  tables: Table[];
}) {
  if (position.action === "block") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-2 py-1 text-xs font-medium text-red-800 dark:bg-red-900/40 dark:text-red-300">
        <Ban className="h-3 w-3" /> Bloquear
      </span>
    );
  }

  if (position.action === "redirect") {
    const target = tables.find((t) => t.id === position.redirect_table_id)?.name ?? "?";
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-violet-100 px-2 py-1 text-xs font-medium text-violet-800 dark:bg-violet-900/40 dark:text-violet-300">
        <Shuffle className="h-3 w-3" /> Redirecionar → {target}
      </span>
    );
  }

  return (
    <div className="flex flex-col gap-1">
      {position.carriers.map((pc) => {
        const carrierName = carriers.find((c) => c.id === pc.carrier_id)?.name ?? pc.carrier_id.slice(0, 8);
        return (
          <span
            key={pc.id}
            className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-2 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-300"
          >
            {position.carriers.length > 1 && (
              <span className="rounded-full bg-indigo-200 px-1.5 text-[10px] text-indigo-900 dark:bg-indigo-500/30 dark:text-indigo-200">
                {pc.weight_percent}%
              </span>
            )}
            {carrierName}
          </span>
        );
      })}
    </div>
  );
}
