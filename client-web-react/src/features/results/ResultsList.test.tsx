import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ResultsList } from "./ResultsList";

const SAMPLE_DATA = {
  summary: "Two great spots.",
  results: [
    {
      name: "Blue Tokai",
      platform: "zomato" as const,
      rating: 4.4,
      cuisines: ["cafe"],
      reason: "Great coffee.",
      redirect_url: "https://www.zomato.com/kolkata/blue-tokai",
      last_updated: "2026-11-28",
    },
    {
      name: "Cafe Example",
      platform: "swiggy" as const,
      rating: 4.2,
      cuisines: ["coffee"],
      reason: "Fast wifi.",
      redirect_url: "https://www.swiggy.com/kolkata/cafe-example",
      last_updated: "2026-11-28",
    },
  ],
  meta: { cache: "hit" as const, request_id: "req-1" },
};

describe("ResultsList", () => {
  it("filters results by platform and resets cleanly", () => {
    render(
      <ResultsList data={SAMPLE_DATA} query="quiet cafe" locationLabel="Salt Lake, Kolkata" />,
    );

    expect(screen.getByText("Blue Tokai")).toBeInTheDocument();
    expect(screen.getByText("Cafe Example")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /zomato/i }));
    expect(screen.getByText("Blue Tokai")).toBeInTheDocument();
    expect(screen.queryByText("Cafe Example")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /swiggy/i }));
    expect(screen.queryByText("Blue Tokai")).not.toBeInTheDocument();
    expect(screen.getByText("Cafe Example")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /all/i }));
    expect(screen.getByText("Blue Tokai")).toBeInTheDocument();
    expect(screen.getByText("Cafe Example")).toBeInTheDocument();
  });
});
