import {
  DEFAULT_RESULT_LIMIT,
  MAX_QUERY_LENGTH,
  QUICK_FILTERS,
  RESULT_LIMIT_OPTIONS,
} from "./constants";

export interface UrlSearchState {
  query: string;
  area: string | null;
  filters: string[];
  limit: number;
}

const VALID_FILTER_IDS = new Set(QUICK_FILTERS.map((f) => f.id));
const VALID_LIMITS = new Set<number>(RESULT_LIMIT_OPTIONS);

export function parseSearchParams(search: string): UrlSearchState {
  const params = new URLSearchParams(search);
  const query = (params.get("q") ?? "").trim().slice(0, MAX_QUERY_LENGTH);
  const rawArea = params.get("area")?.trim() ?? "";
  const area = rawArea ? rawArea.slice(0, 200) : null;

  const rawFilters = params.get("filters") ?? "";
  const filters = rawFilters
    .split(",")
    .map((id) => id.trim())
    .filter((id) => VALID_FILTER_IDS.has(id));

  const parsedLimit = Number.parseInt(params.get("limit") ?? "", 10);
  const limit = VALID_LIMITS.has(parsedLimit) ? parsedLimit : DEFAULT_RESULT_LIMIT;

  return {
    query,
    area,
    filters: Array.from(new Set(filters)),
    limit,
  };
}

export function syncSearchParams(state: {
  query: string;
  area: string;
  filters: string[];
  limit: number;
}): void {
  if (typeof window === "undefined") {
    return;
  }
  const params = new URLSearchParams();
  if (state.query.trim()) {
    params.set("q", state.query.trim());
  }
  if (state.area.trim()) {
    params.set("area", state.area.trim());
  }
  if (state.filters.length > 0) {
    params.set("filters", state.filters.join(","));
  }
  if (state.limit !== DEFAULT_RESULT_LIMIT) {
    params.set("limit", String(state.limit));
  }

  const nextSearch = params.toString();
  const nextUrl = `${window.location.pathname}${nextSearch ? `?${nextSearch}` : ""}${window.location.hash}`;
  window.history.replaceState(null, "", nextUrl);
}
