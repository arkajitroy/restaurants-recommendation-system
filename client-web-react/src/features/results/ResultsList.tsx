import { Sparkles, Zap } from "lucide-react";
import { useMemo, useState } from "react";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { EmptyState } from "../../components/ui/EmptyState";
import { cn } from "../../lib/utils";
import type { Platform, RecommendResponse } from "../search/recommend-schema";
import { RestaurantCard } from "./RestaurantCard";

type PlatformFilter = "all" | Platform;

export interface ResultsListProps {
  data: RecommendResponse;
  query: string;
  locationLabel: string;
  onResetFilters?: () => void;
}

export function ResultsList({ data, query, locationLabel, onResetFilters }: ResultsListProps) {
  const [platformFilter, setPlatformFilter] = useState<PlatformFilter>("all");

  const counts = useMemo(() => {
    let zomato = 0;
    let swiggy = 0;
    for (const item of data.results) {
      if (item.platform === "zomato") {
        zomato += 1;
      } else {
        swiggy += 1;
      }
    }
    return { all: data.results.length, zomato, swiggy };
  }, [data.results]);

  const filteredResults = useMemo(() => {
    if (platformFilter === "all") {
      return data.results;
    }
    return data.results.filter((item) => item.platform === platformFilter);
  }, [data.results, platformFilter]);

  if (data.results.length === 0) {
    return <EmptyState query={query} locationLabel={locationLabel} onReset={onResetFilters} />;
  }

  const filterTabs: Array<{ id: PlatformFilter; label: string; count: number }> = [
    { id: "all", label: "All", count: counts.all },
    { id: "zomato", label: "Zomato", count: counts.zomato },
    { id: "swiggy", label: "Swiggy", count: counts.swiggy },
  ];

  return (
    <section className="space-y-4" aria-label="Recommended restaurants">
      <div className="flex flex-col gap-3 rounded-2xl border border-zinc-200/90 bg-white px-5 py-4 shadow-2xs sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-2.5">
          <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-zinc-700" aria-hidden="true" />
          <p className="text-sm leading-relaxed text-zinc-700">{data.summary}</p>
        </div>

        <div className="flex shrink-0 items-center gap-2 self-start">
          <Badge tone={data.meta.cache === "hit" ? "success" : "neutral"}>
            {data.meta.cache === "hit" ? (
              <>
                <Zap className="h-3 w-3" aria-hidden="true" />
                Cached
              </>
            ) : (
              "Live fetch"
            )}
          </Badge>
          <span className="text-xs text-zinc-400">
            {data.results.length} {data.results.length === 1 ? "pick" : "picks"}
          </span>
        </div>
      </div>

      <div className="flex items-center justify-between gap-3">
        <div
          role="group"
          aria-label="Filter results by platform"
          className="inline-flex rounded-xl border border-zinc-200 bg-white p-1 shadow-2xs"
        >
          {filterTabs.map((tab) => {
            const active = platformFilter === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                aria-pressed={active}
                onClick={() => setPlatformFilter(tab.id)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-medium transition-colors cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-900",
                  active
                    ? "bg-zinc-900 text-white"
                    : "text-zinc-600 hover:bg-zinc-50 hover:text-zinc-900",
                )}
              >
                <span>{tab.label}</span>
                <span className={cn("text-[11px]", active ? "text-zinc-300" : "text-zinc-400")}>
                  {tab.count}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {filteredResults.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-zinc-200 bg-white p-8 text-center">
          <p className="text-sm text-zinc-600">
            No {platformFilter === "zomato" ? "Zomato" : "Swiggy"} picks in this result set.
          </p>
          <div className="mt-3">
            <Button variant="secondary" size="sm" onClick={() => setPlatformFilter("all")}>
              Show all picks
            </Button>
          </div>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {filteredResults.map((restaurant, index) => (
            <RestaurantCard
              key={`${restaurant.redirect_url}-${restaurant.name}`}
              restaurant={restaurant}
              rank={index + 1}
            />
          ))}
        </div>
      )}
    </section>
  );
}
