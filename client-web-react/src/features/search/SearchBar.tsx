import { ArrowRight, Loader2, Search, X } from "lucide-react";
import { type FormEvent, useId } from "react";
import { Button } from "../../components/ui/Button";
import { MAX_QUERY_LENGTH, RESULT_LIMIT_OPTIONS } from "../../lib/constants";

export interface SearchBarProps {
  query: string;
  onQueryChange: (value: string) => void;
  limit: number;
  onLimitChange: (limit: number) => void;
  onSubmit: () => void;
  isLoading: boolean;
  canSubmit: boolean;
}

export function SearchBar({
  query,
  onQueryChange,
  limit,
  onLimitChange,
  onSubmit,
  isLoading,
  canSubmit,
}: SearchBarProps) {
  const inputId = useId();
  const limitId = useId();

  function handleFormSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (canSubmit && !isLoading) {
      onSubmit();
    }
  }

  return (
    <form onSubmit={handleFormSubmit} className="w-full" role="search">
      <div className="flex flex-col gap-2 rounded-2xl border border-zinc-200 bg-white p-2 shadow-sm transition-shadow focus-within:border-zinc-400 focus-within:shadow-md sm:flex-row sm:items-center">
        <div className="relative flex flex-1 items-center">
          <Search
            className="pointer-events-none absolute left-3.5 h-4 w-4 text-zinc-400"
            aria-hidden="true"
          />
          <label htmlFor={inputId} className="sr-only">
            Search restaurants by craving, cuisine, or vibe
          </label>
          <input
            id={inputId}
            type="text"
            value={query}
            onChange={(e) => onQueryChange(e.target.value)}
            placeholder="e.g. quiet cafe with good coffee and wifi"
            maxLength={MAX_QUERY_LENGTH}
            className="h-11 w-full bg-transparent pr-9 pl-10 text-sm text-zinc-900 placeholder:text-zinc-400 focus:outline-none sm:text-[15px]"
          />
          {query ? (
            <button
              type="button"
              onClick={() => onQueryChange("")}
              aria-label="Clear search query"
              className="absolute right-2 rounded-md p-1 text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 cursor-pointer"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          ) : null}
        </div>

        <div className="flex items-center justify-between gap-2 border-t border-zinc-100 pt-2 sm:border-t-0 sm:border-l sm:pt-0 sm:pl-2">
          <div className="flex items-center gap-1.5 pl-2 sm:pl-1">
            <label htmlFor={limitId} className="text-xs text-zinc-500">
              Top
            </label>
            <select
              id={limitId}
              value={limit}
              onChange={(e) => onLimitChange(Number(e.target.value))}
              className="h-8 rounded-lg border border-zinc-200 bg-zinc-50 px-2 text-xs font-medium text-zinc-700 focus:border-zinc-900 focus:outline-none cursor-pointer"
            >
              {RESULT_LIMIT_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </div>

          <Button
            type="submit"
            size="md"
            disabled={!canSubmit || isLoading}
            className="h-10 min-w-[116px] rounded-xl"
          >
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                Searching
              </>
            ) : (
              <>
                Find spots
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </>
            )}
          </Button>
        </div>
      </div>
    </form>
  );
}
