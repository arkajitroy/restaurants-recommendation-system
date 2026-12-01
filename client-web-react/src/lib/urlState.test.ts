import { describe, expect, it } from "vitest";
import { parseSearchParams } from "./urlState";

describe("parseSearchParams", () => {
  it("parses valid query, area, filters, and limit", () => {
    const parsed = parseSearchParams("?q=quiet+cafe&area=Salt+Lake%2C+Kolkata&filters=budget,date-night&limit=8");
    expect(parsed).toEqual({
      query: "quiet cafe",
      area: "Salt Lake, Kolkata",
      filters: ["budget", "date-night"],
      limit: 8,
    });
  });

  it("ignores unknown filter IDs and invalid limits", () => {
    const parsed = parseSearchParams("?q=momos&filters=budget,unknown&limit=99");
    expect(parsed).toEqual({
      query: "momos",
      area: null,
      filters: ["budget"],
      limit: 5,
    });
  });
});
