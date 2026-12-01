import { SearchX } from "lucide-react";
import { Button } from "./Button";

export interface EmptyStateProps {
  query: string;
  locationLabel: string;
  onReset?: () => void;
}

export function EmptyState({ query, locationLabel, onReset }: EmptyStateProps) {
  return (
    <div className="rounded-2xl border border-dashed border-zinc-200 bg-white p-8 text-center sm:p-10">
      <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-zinc-100 text-zinc-500">
        <SearchX className="h-5 w-5" aria-hidden="true" />
      </div>
      <h2 className="text-base font-semibold text-zinc-900">No matching restaurants found</h2>
      <p className="mx-auto mt-1.5 max-w-md text-sm text-zinc-600">
        We couldn&apos;t find strong matches for{" "}
        <span className="font-medium text-zinc-800">&ldquo;{query}&rdquo;</span> near{" "}
        <span className="font-medium text-zinc-800">{locationLabel}</span>. Try broadening your
        craving or removing a filter.
      </p>
      {onReset ? (
        <div className="mt-5">
          <Button variant="secondary" size="sm" onClick={onReset}>
            Clear filters
          </Button>
        </div>
      ) : null}
    </div>
  );
}
