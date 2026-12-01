import {
  type RecommendRequest,
  RecommendRequestSchema,
  type RecommendResponse,
  RecommendResponseSchema,
} from "./recommend-schema";
import { ApiClientError, apiPost } from "../../lib/api/client";

export async function fetchRecommendations(
  input: RecommendRequest,
  signal?: AbortSignal,
): Promise<RecommendResponse> {
  const payload = RecommendRequestSchema.parse(input);
  const raw = await apiPost<unknown>("/api/v1/recommend", payload, { signal });
  const parsed = RecommendResponseSchema.safeParse(raw);

  if (!parsed.success) {
    throw new ApiClientError("Received an unexpected response format from the server.", {
      status: 502,
      code: "invalid_response_schema",
    });
  }

  return parsed.data;
}
