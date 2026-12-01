import { useEffect, useState } from "react";

export interface ResultsSkeletonProps {
  count?: number;
}

export function ResultsSkeleton({ count = 4 }: ResultsSkeletonProps) {
  const [isSlowFetch, setIsSlowFetch] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => setIsSlowFetch(true), 1500);
    return () => window.clearTimeout(timer);
  }, []);

  return (
    <div className="space-y-4" aria-busy="true" aria-label="Loading recommendations">
      <div className="flex items-center justify-between rounded-2xl border border-zinc-200/80 bg-white px-5 py-4">
        <div className="space-y-2 flex-1">
          <div className="h-3.5 w-3/4 animate-pulse rounded bg-zinc-200" />
          <div className="h-3 w-1/2 animate-pulse rounded bg-zinc-100" />
        </div>
        {isSlowFetch ? (
          <span className="ml-4 shrink-0 text-xs font-medium text-zinc-500">
            Fetching live listings for this area...
          </span>
        ) : null}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {Array.from({ length: count }).map((_, index) => (
          <div
            key={index}
            className="rounded-2xl border border-zinc-200/80 bg-white p-5 space-y-3"
          >
            <div className="flex items-center justify-between gap-3">
              <div className="h-4 w-40 animate-pulse rounded bg-zinc-200" />
              <div className="h-5 w-20 animate-pulse rounded-full bg-zinc-100" />
            </div>
            <div className="flex gap-1.5">
              <div className="h-4 w-14 animate-pulse rounded bg-zinc-100" />
              <div className="h-4 w-16 animate-pulse rounded bg-zinc-100" />
            </div>
            <div className="space-y-2 pt-1">
              <div className="h-3 w-full animate-pulse rounded bg-zinc-100" />
              <div className="h-3 w-5/6 animate-pulse rounded bg-zinc-100" />
            </div>
            <div className="flex items-center justify-between border-t border-zinc-100 pt-3.5">
              <div className="h-3 w-28 animate-pulse rounded bg-zinc-100" />
              <div className="h-7 w-28 animate-pulse rounded-lg bg-zinc-200" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
