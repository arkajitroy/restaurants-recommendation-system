export interface QuickFilter {
  id: string;
  label: string;
  queryFragment: string;
}

export const QUICK_FILTERS: readonly QuickFilter[] = [
  { id: "budget", label: "Budget", queryFragment: "budget-friendly" },
  { id: "date-night", label: "Date night", queryFragment: "date night" },
  { id: "late-night", label: "Late night", queryFragment: "open late night" },
  { id: "quiet-work", label: "Quiet / Work-friendly", queryFragment: "quiet work-friendly with wifi" },
] as const;

export const EXAMPLE_QUERIES: readonly string[] = [
  "quiet cafe with good coffee and wifi",
  "authentic momos and Tibetan food",
  "rooftop dinner for a date night",
  "budget south indian breakfast",
] as const;

export const SUGGESTED_LOCATIONS: readonly { label: string; lat: number; lng: number }[] = [
  { label: "Salt Lake, Kolkata", lat: 22.58, lng: 88.41 },
  { label: "Park Street, Kolkata", lat: 22.5535, lng: 88.3529 },
  { label: "Indiranagar, Bengaluru", lat: 12.9784, lng: 77.6408 },
  { label: "Bandra West, Mumbai", lat: 19.0596, lng: 72.8295 },
] as const;

export const DEFAULT_LOCATION = SUGGESTED_LOCATIONS[0];

export const STORAGE_KEYS = {
  location: "dinescout.last_location.v1",
  recentSearches: "dinescout.recent_searches.v1",
} as const;

export const MAX_RECENT_SEARCHES = 5;

export const RESULT_LIMIT_OPTIONS = [3, 5, 8] as const;
export const DEFAULT_RESULT_LIMIT = 5;
export const MAX_QUERY_LENGTH = 300;
