import { History, Utensils } from "lucide-react";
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
  EXAMPLE_QUERIES,
  MAX_QUERY_LENGTH,
  MAX_RECENT_SEARCHES,
  QUICK_FILTERS,
  STORAGE_KEYS,
} from "./lib/constants";
import { parseSearchParams, syncSearchParams } from "./lib/urlState";
import { buildEffectiveQuery } from "./lib/utils";
import type { LocationInput, RecommendRequest } from "./features/search/recommend-schema";

interface RecentSearch {
  query: string;
  locationLabel: string;
  filters: string[];
}

function getFilterFragments(filterIds: string[]): string[] {
  return QUICK_FILTERS.filter((filter) => filterIds.includes(filter.id)).map(
    (filter) => filter.queryFragment,
  );
}

export function App() {
  const [initialUrlState] = useState(() =>
    typeof window !== "undefined"
      ? parseSearchParams(window.location.search)
      : { query: "", area: null, filters: [], limit: 5 },
  );

  const [storedLocation, setStoredLocation] = useLocalStorage<LocationInput>(
    STORAGE_KEYS.location,
    DEFAULT_LOCATION,
  );
  const [recentSearches, setRecentSearches] = useLocalStorage<RecentSearch[]>(
    STORAGE_KEYS.recentSearches,
    [],
  );

  const [location, setLocationState] = useState<LocationInput>(() =>
    initialUrlState.area ? { label: initialUrlState.area, lat: null, lng: null } : storedLocation,
  );
  const [query, setQuery] = useState(initialUrlState.query);
  const [selectedFilters, setSelectedFilters] = useState<string[]>(initialUrlState.filters);
  const [limit, setLimit] = useState<number>(initialUrlState.limit);
  const [submittedRequest, setSubmittedRequest] = useState<RecommendRequest | null>(() => {
    const initialFragments = getFilterFragments(initialUrlState.filters);
    const effective = buildEffectiveQuery(initialUrlState.query, initialFragments).slice(
      0,
      MAX_QUERY_LENGTH,
    );
    const areaLabel = (initialUrlState.area ?? storedLocation.label).trim();
    if (!effective || !areaLabel) {
      return null;
    }
    return {
      query: effective,
      location: {
        label: areaLabel,
        lat: initialUrlState.area ? null : (storedLocation.lat ?? null),
        lng: initialUrlState.area ? null : (storedLocation.lng ?? null),
      },
      limit: initialUrlState.limit,
    };
  });

  const activeFilterFragments = useMemo(
    () => getFilterFragments(selectedFilters),
    [selectedFilters],
  );

  const effectiveQuery = useMemo(
    () => buildEffectiveQuery(query, activeFilterFragments).slice(0, MAX_QUERY_LENGTH),
    [query, activeFilterFragments],
  );

  const canSubmit = effectiveQuery.trim().length > 0 && location.label.trim().length > 0;

  const { data, error, isFetching, refetch } = useRecommend(submittedRequest);

  function handleLocationChange(next: LocationInput) {
    setLocationState(next);
    setStoredLocation(next);
    if (submittedRequest !== null || query.trim().length > 0) {
      triggerSearch({ location: next });
    }
  }

  function recordRecentSearch(entry: RecentSearch) {
    const key = `${entry.query.toLowerCase()}|${entry.locationLabel.toLowerCase()}|${entry.filters.join(",")}`;
    setRecentSearches((prev) => {
      const filtered = prev.filter(
        (item) =>
          `${item.query.toLowerCase()}|${item.locationLabel.toLowerCase()}|${item.filters.join(",")}` !==
          key,
      );
      return [entry, ...filtered].slice(0, MAX_RECENT_SEARCHES);
    });
  }

  function triggerSearch(override?: {
    query?: string;
    location?: LocationInput;
    filters?: string[];
  }) {
    const nextRawQuery = override?.query ?? query;
    const nextFilters = override?.filters ?? selectedFilters;
    const nextLocation = override?.location ?? location;
    const nextEffective = buildEffectiveQuery(nextRawQuery, getFilterFragments(nextFilters)).slice(
      0,
      MAX_QUERY_LENGTH,
    );

    if (!nextEffective.trim() || !nextLocation.label.trim()) {
      return;
    }

    const trimmedArea = nextLocation.label.trim();
    syncSearchParams({
      query: nextRawQuery,
      area: trimmedArea,
      filters: nextFilters,
      limit,
    });

    if (nextRawQuery.trim()) {
      recordRecentSearch({
        query: nextRawQuery.trim(),
        locationLabel: trimmedArea,
        filters: nextFilters,
      });
    }

    setSubmittedRequest({
      query: nextEffective,
      location: {
        label: trimmedArea,
        lat: nextLocation.lat ?? null,
        lng: nextLocation.lng ?? null,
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
    triggerSearch({ query: example });
  }

  function handleRecentClick(recent: RecentSearch) {
    const nextLocation: LocationInput = { label: recent.locationLabel, lat: null, lng: null };
    setQuery(recent.query);
    setSelectedFilters(recent.filters);
    setLocationState(nextLocation);
    setStoredLocation(nextLocation);
    triggerSearch({
      query: recent.query,
      location: nextLocation,
      filters: recent.filters,
    });
  }

  function handleResetFilters() {
    setSelectedFilters([]);
    if (query.trim()) {
      triggerSearch({ filters: [] });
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

          <LocationPicker value={location} onChange={handleLocationChange} />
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
              key={data.meta.request_id}
              data={data}
              query={submittedRequest.query}
              locationLabel={submittedRequest.location.label}
              onResetFilters={selectedFilters.length > 0 ? handleResetFilters : undefined}
            />
          ) : (
            <div className="mx-auto mt-4 max-w-2xl space-y-4">
              {recentSearches.length > 0 ? (
                <div className="rounded-2xl border border-zinc-200/80 bg-white p-5 shadow-2xs">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 text-xs font-medium uppercase tracking-wider text-zinc-400">
                      <History className="h-3.5 w-3.5" aria-hidden="true" />
                      Recent searches
                    </span>
                    <button
                      type="button"
                      onClick={() => setRecentSearches([])}
                      className="text-xs text-zinc-400 hover:text-zinc-700 cursor-pointer"
                    >
                      Clear
                    </button>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {recentSearches.map((recent) => (
                      <button
                        key={`${recent.query}-${recent.locationLabel}-${recent.filters.join(",")}`}
                        type="button"
                        onClick={() => handleRecentClick(recent)}
                        className="inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-zinc-50/70 px-3.5 py-1.5 text-xs text-zinc-700 transition-colors hover:border-zinc-300 hover:bg-zinc-100 cursor-pointer"
                      >
                        <span className="font-medium text-zinc-800">{recent.query}</span>
                        <span className="text-zinc-400">· {recent.locationLabel}</span>
                      </button>
                    ))}
                  </div>
                </div>
              ) : null}

              <div className="rounded-2xl border border-zinc-200/80 bg-white p-6 text-center shadow-2xs">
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
