import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ApiClientError } from "../../lib/api/client";
import { ErrorState } from "./ErrorState";

describe("ErrorState", () => {
  it("renders a friendly rate-limit message with retry-after hint", () => {
    const onRetry = vi.fn();
    render(
      <ErrorState
        error={
          new ApiClientError("tavily rate limit reached", {
            status: 503,
            code: "rate_limited",
            retryAfterSeconds: 12,
          })
        }
        onRetry={onRetry}
      />,
    );

    expect(screen.getByText("Too many requests right now")).toBeInTheDocument();
    expect(screen.getByText(/12 seconds/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /try again/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("renders a quota-exhausted message", () => {
    render(
      <ErrorState
        error={
          new ApiClientError("budget exhausted", {
            status: 503,
            code: "budget_exhausted",
          })
        }
      />,
    );

    expect(screen.getByText("Live search quota reached")).toBeInTheDocument();
  });
});
