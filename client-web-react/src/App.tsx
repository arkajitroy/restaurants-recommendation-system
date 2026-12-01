import { Utensils } from "lucide-react";
import { useMemo, useState } from "react";
import { ErrorState } from "./components/ui/ErrorState";
import { LocationPicker } from "./features/location/LocationPicker";
import { ResultsList } from "./features/results/ResultsList";
import { ResultsSkeleton } from "./features/results/Skeletons";
import { FilterChips } from "./features/search/FilterChips";
import { SearchBar } from "./features/search/SearchBar";
import { useRecommend } from "./features/search/useRecommend";
import { useLocalStorage } from "./hooks/useLocalStorage";
import {
  DEFAULT_LOCATION,
  DEFAULT_RESULT_LIMIT,
  EXAMPLE_QUERIES,
  MAX_QUERY_LENGTH,
  QUICK_FILTERS,
  STORAGE_KEYS,
} from "./lib/constants";
import { buildEffectiveQuery } from "./lib/utils";
import type { LocationInput, RecommendRequest } from "./features/search/recommend-schema";

export function App() {
  const [location, setLocation] = useLocalStorage<LocationInput>(
    STORAGE_KEYS.location,
    DEFAULT_LOCATION,
  );
  const [query, setQuery] = useState("");
  const [selectedFilters, setSelectedFilters] = useState<string[]>([]);
  const [limit, setLimit] = useState<number>(DEFAULT_RESULT_LIMIT);
  const [submittedRequest, setSubmittedRequest] = useState<RecommendRequest | null>(null);

  const activeFilterFragments = useMemo(
    () =>
      QUICK_FILTERS.filter((filter) => selectedFilters.includes(filter.id)).map(
        (filter) => filter.queryFragment,
      ),
    [selectedFilters],
  );

  const effectiveQuery = useMemo(
    () => buildEffectiveQuery(query, activeFilterFragments).slice(0, MAX_QUERY_LENGTH),
    [query, activeFilterFragments],
  );

  const canSubmit = effectiveQuery.trim().length > 0 && location.label.trim().length > 0;

  const { data, error, isFetching, refetch } = useRecommend(submittedRequest);

  function triggerSearch(overrideQuery?: string) {
    const baseQuery = overrideQuery ?? query;
    const nextEffective = buildEffectiveQuery(baseQuery, activeFilterFragments).slice(
      0,
      MAX_QUERY_LENGTH,
    );
    if (!nextEffective.trim() || !location.label.trim()) {
      return;
    }
    setSubmittedRequest({
      query: nextEffective,
      location: {
        label: location.label.trim(),
        lat: location.lat ?? null,
        lng: location.lng ?? null,
      },
      limit,
    });
  }

  function handleToggleFilter(id: string) {
    setSelectedFilters((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  }

  function handleExampleClick(example: string) {
    setQuery(example);
    triggerSearch(example);
  }

  function handleResetFilters() {
    setSelectedFilters([]);
    if (query.trim()) {
      setSubmittedRequest({
        query: query.trim().slice(0, MAX_QUERY_LENGTH),
        location: {
          label: location.label.trim(),
          lat: location.lat ?? null,
          lng: location.lng ?? null,
        },
        limit,
      });
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-zinc-50/70 text-zinc-900">
      <header className="sticky top-0 z-20 border-b border-zinc-200/80 bg-white/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-zinc-900 text-white shadow-2xs">
              <Utensils className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <span className="text-sm font-semibold tracking-tight text-zinc-900">DineScout</span>
              <span className="ml-2 hidden rounded-md bg-zinc-100 px-1.5 py-0.5 text-[10px] font-medium text-zinc-500 sm:inline-block">
                Beta
              </span>
            </div>
          </div>

          <LocationPicker value={location} onChange={setLocation} />
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-4 py-8 sm:px-6 sm:py-12">
        <section className="mx-auto w-full max-w-3xl space-y-5">
          <div className="space-y-2 text-center">
            <h1 className="text-2xl font-semibold tracking-tight text-zinc-900 sm:text-3xl">
              Find the right place to eat, grounded in real reviews
            </h1>
            <p className="text-sm text-zinc-500 sm:text-[15px]">
              Describe the vibe, dish, or occasion. Every pick links directly to Zomato or Swiggy.
            </p>
          </div>

          <SearchBar
            query={query}
            onQueryChange={setQuery}
            limit={limit}
            onLimitChange={setLimit}
            onSubmit={() => triggerSearch()}
            isLoading={isFetching}
            canSubmit={canSubmit}
          />

          <div className="flex flex-col items-start justify-between gap-3 sm:flex-row sm:items-center">
            <FilterChips selectedIds={selectedFilters} onToggle={handleToggleFilter} />
            {effectiveQuery && selectedFilters.length > 0 ? (
              <span className="text-[11px] text-zinc-400">
                Sending: <span className="text-zinc-600">{effectiveQuery}</span>
              </span>
            ) : null}
          </div>
        </section>

        <section className="mt-8 w-full flex-1" aria-live="polite">
          {isFetching ? (
            <ResultsSkeleton count={Math.min(limit, 4)} />
          ) : error ? (
            <ErrorState error={error} onRetry={() => void refetch()} />
          ) : data && submittedRequest ? (
            <ResultsList
              data={data}
              query={submittedRequest.query}
              locationLabel={submittedRequest.location.label}
              onResetFilters={selectedFilters.length > 0 ? handleResetFilters : undefined}
            />
          ) : (
            <div className="mx-auto mt-4 max-w-2xl rounded-2xl border border-zinc-200/80 bg-white p-6 text-center shadow-2xs">
              <p className="text-xs font-medium uppercase tracking-wider text-zinc-400">
                Try a search
              </p>
              <div className="mt-3 flex flex-wrap justify-center gap-2">
                {EXAMPLE_QUERIES.map((example) => (
                  <button
                    key={example}
                    type="button"
                    onClick={() => handleExampleClick(example)}
                    className="rounded-full border border-zinc-200 bg-zinc-50/70 px-3.5 py-1.5 text-xs text-zinc-700 transition-colors hover:border-zinc-300 hover:bg-zinc-100 cursor-pointer"
                  >
                    {example}
                  </button>
                ))}
              </div>
            </div>
          )}
        </section>
      </main>

      <footer className="border-t border-zinc-200/70 bg-white/60 py-5">
        <div className="mx-auto flex max-w-5xl flex-col items-center justify-between gap-2 px-4 text-xs text-zinc-400 sm:flex-row sm:px-6">
          <span>DineScout · Grounded restaurant discovery</span>
          <span>Ratings and availability are cached from search snippets and may be outdated.</span>
        </div>
      </footer>
    </div>
  );
}
