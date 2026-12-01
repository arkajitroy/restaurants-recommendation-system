import { QUICK_FILTERS } from "../../lib/constants";
import { cn } from "../../lib/utils";

export interface FilterChipsProps {
  selectedIds: string[];
  onToggle: (id: string) => void;
}

export function FilterChips({ selectedIds, onToggle }: FilterChipsProps) {
  return (
    <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Quick filters">
      {QUICK_FILTERS.map((filter) => {
        const active = selectedIds.includes(filter.id);
        return (
          <button
            key={filter.id}
            type="button"
            aria-pressed={active}
            onClick={() => onToggle(filter.id)}
            className={cn(
              "inline-flex h-8 items-center rounded-full border px-3.5 text-xs font-medium transition-all cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-900",
              active
                ? "border-zinc-900 bg-zinc-900 text-white shadow-2xs"
                : "border-zinc-200 bg-white text-zinc-600 hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-900",
            )}
          >
            {filter.label}
          </button>
        );
      })}
    </div>
  );
}
