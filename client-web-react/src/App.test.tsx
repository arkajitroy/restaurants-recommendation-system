import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { AppProviders } from "./components/providers/app-provider";

describe("App search flow", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
    window.history.replaceState(null, "", "/");
  });

  it("submits query with active filter chip, updates URL, and saves recent search", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          summary: "Great quiet cafes in Salt Lake.",
          results: [
            {
              name: "Blue Tokai Coffee Roasters",
              platform: "zomato",
              rating: 4.4,
              cuisines: ["cafe", "coffee"],
              reason: "Known for filter coffee and fast wifi.",
              redirect_url: "https://www.zomato.com/kolkata/blue-tokai-salt-lake",
              last_updated: "2026-11-20",
            },
          ],
          meta: { cache: "hit", request_id: "req-1" },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const user = userEvent.setup();
    render(
      <AppProviders>
        <App />
      </AppProviders>,
    );

    await user.click(screen.getByRole("button", { name: "Budget" }));
    await user.type(
      screen.getByLabelText(/search restaurants by craving/i),
      "quiet cafe with wifi",
    );
    await user.click(screen.getByRole("button", { name: /find spots/i }));

    await waitFor(() => {
      expect(screen.getByText("Blue Tokai Coffee Roasters")).toBeInTheDocument();
    });

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [, init] = fetchMock.mock.calls[0];
    const sentBody = JSON.parse(String(init?.body)) as { query: string };
    expect(sentBody.query).toBe("quiet cafe with wifi, budget-friendly");
    expect(screen.getByText("Cached")).toBeInTheDocument();
    expect(window.location.search).toContain("q=quiet+cafe+with+wifi");
    expect(window.localStorage.getItem("dinescout.recent_searches.v1")).toContain(
      "quiet cafe with wifi",
    );
  });
});
