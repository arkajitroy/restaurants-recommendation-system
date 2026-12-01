import { z } from "zod";

export const PlatformSchema = z.enum(["zomato", "swiggy"]);
export type Platform = z.infer<typeof PlatformSchema>;

export const LocationInputSchema = z.object({
  label: z.string().trim().min(1, "Enter an area or city").max(200),
  lat: z.number().min(-90).max(90).nullable().optional(),
  lng: z.number().min(-180).max(180).nullable().optional(),
});
export type LocationInput = z.infer<typeof LocationInputSchema>;

export const RecommendRequestSchema = z.object({
  query: z.string().trim().min(1, "Describe what you are craving").max(300),
  location: LocationInputSchema,
  limit: z.number().int().min(1).max(10).default(5),
});
export type RecommendRequest = z.infer<typeof RecommendRequestSchema>;

export const RestaurantResultSchema = z.object({
  name: z.string().min(1),
  platform: PlatformSchema,
  rating: z.number().min(0).max(5).nullable(),
  cuisines: z.array(z.string()).default([]),
  reason: z.string(),
  redirect_url: z.url(),
  last_updated: z.string().min(1),
});
export type RestaurantResult = z.infer<typeof RestaurantResultSchema>;

export const RecommendMetaSchema = z.object({
  cache: z.enum(["hit", "miss"]),
  request_id: z.string(),
});
export type RecommendMeta = z.infer<typeof RecommendMetaSchema>;

export const RecommendResponseSchema = z.object({
  summary: z.string(),
  results: z.array(RestaurantResultSchema),
  meta: RecommendMetaSchema,
});
export type RecommendResponse = z.infer<typeof RecommendResponseSchema>;

export const ApiErrorBodySchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
  }),
});
