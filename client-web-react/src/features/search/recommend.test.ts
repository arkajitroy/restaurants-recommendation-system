import { describe, expect, it } from "vitest";
import { buildEffectiveQuery } from "../../lib/utils";
import { RecommendRequestSchema, RecommendResponseSchema } from "./recommend-schema";

describe("RecommendResponseSchema", () => {
  it("parses a valid backend recommendation payload", () => {
    const parsed = RecommendResponseSchema.parse({
      summary: "Top picks for quiet work-friendly cafes near Salt Lake.",
      results: [
        {
          name: "Blue Tokai Coffee Roasters",
          platform: "zomato",
          rating: 4.4,
          cuisines: ["cafe", "coffee"],
          reason: "Reviewers highlight calm seating and fast wifi.",
          redirect_url: "https://www.zomato.com/kolkata/blue-tokai-salt-lake",
          last_updated: "2026-11-20",
        },
      ],
      meta: { cache: "hit", request_id: "req-123" },
    });

    expect(parsed.results).toHaveLength(1);
    expect(parsed.meta.cache).toBe("hit");
  });

  it("rejects non-URL redirect_url values", () => {
    const result = RecommendResponseSchema.safeParse({
      summary: "Summary",
      results: [
        {
          name: "Cafe Example",
          platform: "swiggy",
          rating: null,
          cuisines: [],
          reason: "Good coffee.",
          redirect_url: "not-a-url",
          last_updated: "2026-11-20",
        },
      ],
      meta: { cache: "miss", request_id: "req-456" },
    });

    expect(result.success).toBe(false);
  });
});

describe("RecommendRequestSchema", () => {
  it("rejects empty queries", () => {
    const result = RecommendRequestSchema.safeParse({
      query: "   ",
      location: { label: "Salt Lake, Kolkata" },
      limit: 5,
    });
    expect(result.success).toBe(false);
  });
});

describe("buildEffectiveQuery", () => {
  it("appends active filter fragments without duplicating existing terms", () => {
    expect(buildEffectiveQuery("quiet cafe", ["budget-friendly", "date night"])).toBe(
      "quiet cafe, budget-friendly, date night",
    );
    expect(buildEffectiveQuery("budget-friendly cafe", ["budget-friendly", "date night"])).toBe(
      "budget-friendly cafe, date night",
    );
  });
});
