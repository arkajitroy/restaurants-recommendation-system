import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RestaurantCard } from "./RestaurantCard";

describe("RestaurantCard", () => {
  it("renders restaurant details and a safe external redirect link", () => {
    render(
      <RestaurantCard
        rank={1}
        restaurant={{
          name: "Cafe Example",
          platform: "zomato",
          rating: 4.3,
          cuisines: ["cafe", "desserts"],
          reason: "Reviewers mention calm seating and strong filter coffee.",
          redirect_url: "https://www.zomato.com/kolkata/cafe-example",
          last_updated: "2026-11-20",
        }}
      />,
    );

    expect(screen.getByText("Cafe Example")).toBeInTheDocument();
    expect(screen.getByText("4.3")).toBeInTheDocument();
    expect(screen.getByText("Zomato")).toBeInTheDocument();
    expect(screen.getByText("cafe")).toBeInTheDocument();
    expect(
      screen.getByText("Reviewers mention calm seating and strong filter coffee."),
    ).toBeInTheDocument();
    expect(screen.getByText(/may be outdated/i)).toBeInTheDocument();

    const link = screen.getByRole("link", { name: /view on zomato/i });
    expect(link).toHaveAttribute("href", "https://www.zomato.com/kolkata/cafe-example");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("displays 'New' when rating is null", () => {
    render(
      <RestaurantCard
        rank={2}
        restaurant={{
          name: "New Swiggy Spot",
          platform: "swiggy",
          rating: null,
          cuisines: [],
          reason: "Freshly listed.",
          redirect_url: "https://www.swiggy.com/kolkata/new-spot",
          last_updated: "2026-11-20",
        }}
      />,
    );

    expect(screen.getByText("New")).toBeInTheDocument();
    expect(screen.getByText("Swiggy")).toBeInTheDocument();
  });

  it("copies restaurant name and link to clipboard", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    render(
      <RestaurantCard
        rank={1}
        restaurant={{
          name: "Cafe Example",
          platform: "zomato",
          rating: 4.3,
          cuisines: ["cafe"],
          reason: "Calm seating.",
          redirect_url: "https://www.zomato.com/kolkata/cafe-example",
          last_updated: "2026-11-20",
        }}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: /copy cafe example link/i }));

    await waitFor(() => {
      expect(writeText).toHaveBeenCalledWith(
        "Cafe Example — https://www.zomato.com/kolkata/cafe-example",
      );
    });
    expect(screen.getByText("Copied")).toBeInTheDocument();
  });
});
