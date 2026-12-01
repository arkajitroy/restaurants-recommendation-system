import { useQuery } from "@tanstack/react-query";
import { fetchRecommendations } from "./recommend";
import type { RecommendRequest } from "./recommend-schema";

export function useRecommend(request: RecommendRequest | null) {
  return useQuery({
    queryKey: ["recommend", request],
    queryFn: ({ signal }) => {
      if (!request) {
        throw new Error("Missing search request");
      }
      return fetchRecommendations(request, signal);
    },
    enabled: request !== null,
    staleTime: 5 * 60 * 1000,
    retry: false,
  });
}
