import { AlertCircle, Clock, RefreshCw, WifiOff } from "lucide-react";
import { ApiClientError } from "../../lib/api/client";
import { Button } from "./Button";

export interface ErrorStateProps {
  error: Error;
  onRetry?: () => void;
}

export function ErrorState({ error, onRetry }: ErrorStateProps) {
  const isApiError = error instanceof ApiClientError;
  const isRateLimit = isApiError && (error.code === "rate_limited" || error.status === 429);
  const isBudget = isApiError && error.code === "budget_exhausted";
  const isNetwork = isApiError && error.code === "network_error";

  let title = "Something went wrong";
  let description = error.message || "We couldn't complete your search right now.";
  let Icon = AlertCircle;

  if (isRateLimit) {
    title = "Too many requests right now";
    const waitHint = error.retryAfterSeconds
      ? ` Please wait about ${error.retryAfterSeconds} seconds before trying again.`
      : " Please wait a moment before trying again.";
    description = `Our search or AI provider hit a temporary rate limit.${waitHint}`;
    Icon = Clock;
  } else if (isBudget) {
    title = "Live search quota reached";
    description =
      "Monthly live-search credits are exhausted. Try a broader or previously cached area.";
    Icon = Clock;
  } else if (isNetwork) {
    title = "Server unreachable";
    description = error.message;
    Icon = WifiOff;
  }

  return (
    <div
      role="alert"
      className="rounded-2xl border border-rose-200/80 bg-rose-50/50 p-6 text-center sm:p-8"
    >
      <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-rose-100 text-rose-700">
        <Icon className="h-5 w-5" aria-hidden="true" />
      </div>
      <h2 className="text-base font-semibold text-zinc-900">{title}</h2>
      <p className="mx-auto mt-1.5 max-w-md text-sm text-zinc-600">{description}</p>
      {onRetry ? (
        <div className="mt-5">
          <Button variant="secondary" size="sm" onClick={onRetry}>
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Try again
          </Button>
        </div>
      ) : null}
    </div>
  );
}
