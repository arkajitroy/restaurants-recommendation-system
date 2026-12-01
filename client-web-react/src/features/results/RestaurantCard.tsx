import { Check, Copy, ExternalLink, Star } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Badge } from "../../components/ui/Badge";
import { formatDate, formatRating } from "../../lib/utils";
import type { RestaurantResult } from "../search/recommend-schema";

export interface RestaurantCardProps {
  restaurant: RestaurantResult;
  rank: number;
}

export function RestaurantCard({ restaurant, rank }: RestaurantCardProps) {
  const [copied, setCopied] = useState(false);
  const timerRef = useRef<number | null>(null);
  const platformLabel = restaurant.platform === "zomato" ? "Zomato" : "Swiggy";

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  async function handleCopyLink() {
    try {
      await navigator.clipboard?.writeText(`${restaurant.name} — ${restaurant.redirect_url}`);
      setCopied(true);
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
      timerRef.current = window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API may be unavailable in insecure contexts.
    }
  }

  return (
    <article className="group flex flex-col justify-between rounded-2xl border border-zinc-200/90 bg-white p-5 shadow-2xs transition-all hover:border-zinc-300 hover:shadow-sm">
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-zinc-100 text-[11px] font-semibold text-zinc-600">
                {rank}
              </span>
              <h3 className="truncate text-base font-semibold tracking-tight text-zinc-900">
                {restaurant.name}
              </h3>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-1.5">
            <Badge tone={restaurant.platform}>{platformLabel}</Badge>
            <span
              className="inline-flex items-center gap-1 rounded-full border border-zinc-200 bg-zinc-50 px-2.5 py-0.5 text-xs font-semibold text-zinc-800"
              aria-label={
                restaurant.rating !== null ? `Rated ${restaurant.rating} out of 5` : "No rating"
              }
            >
              <Star className="h-3 w-3 fill-amber-400 text-amber-400" aria-hidden="true" />
              {formatRating(restaurant.rating)}
            </span>
          </div>
        </div>

        {restaurant.cuisines.length > 0 ? (
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {restaurant.cuisines.slice(0, 4).map((cuisine) => (
              <span
                key={cuisine}
                className="rounded-md bg-zinc-100/80 px-2 py-0.5 text-[11px] font-medium capitalize text-zinc-600"
              >
                {cuisine}
              </span>
            ))}
          </div>
        ) : null}

        <p className="mt-3 text-sm leading-relaxed text-zinc-600">{restaurant.reason}</p>
      </div>

      <div className="mt-5 flex items-center justify-between gap-2 border-t border-zinc-100 pt-3.5">
        <span
          className="text-[11px] text-zinc-400"
          title="Restaurant details are cached from search snippets and may change."
        >
          Updated {formatDate(restaurant.last_updated)} · may be outdated
        </span>

        <div className="flex shrink-0 items-center gap-1.5">
          <button
            type="button"
            onClick={() => void handleCopyLink()}
            aria-label={copied ? `Copied ${restaurant.name} link` : `Copy ${restaurant.name} link`}
            title={copied ? "Copied!" : "Copy restaurant link"}
            className="inline-flex h-7.5 items-center gap-1 rounded-lg border border-zinc-200 bg-white px-2 text-xs text-zinc-600 transition-colors hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-900 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-900"
          >
            {copied ? (
              <>
                <Check className="h-3 w-3 text-emerald-600" aria-hidden="true" />
                <span className="text-[11px] font-medium text-emerald-700">Copied</span>
              </>
            ) : (
              <Copy className="h-3 w-3" aria-hidden="true" />
            )}
          </button>

          <a
            href={restaurant.redirect_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 bg-white px-3 py-1.5 text-xs font-medium text-zinc-800 transition-colors hover:border-zinc-900 hover:bg-zinc-900 hover:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-900"
          >
            View on {platformLabel}
            <ExternalLink className="h-3 w-3" aria-hidden="true" />
          </a>
        </div>
      </div>
    </article>
  );
}
