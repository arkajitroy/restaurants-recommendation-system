import { Sparkles, Zap } from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { EmptyState } from "../../components/ui/EmptyState";
import type { RecommendResponse } from "../search/recommend-schema";
import { RestaurantCard } from "./RestaurantCard";

export interface ResultsListProps {
  data: RecommendResponse;
  query: string;
  locationLabel: string;
  onResetFilters?: () => void;
}

export function ResultsList({ data, query, locationLabel, onResetFilters }: ResultsListProps) {
  if (data.results.length === 0) {
    return <EmptyState query={query} locationLabel={locationLabel} onReset={onResetFilters} />;
  }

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

      <div className="grid gap-4 sm:grid-cols-2">
        {data.results.map((restaurant, index) => (
          <RestaurantCard
            key={`${restaurant.redirect_url}-${restaurant.name}`}
            restaurant={restaurant}
            rank={index + 1}
          />
        ))}
      </div>
    </section>
  );
}
