import { ApiErrorBodySchema } from "../../features/search/recommend-schema";

const DEFAULT_API_BASE_URL = "http://localhost:8000";

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL as string | undefined;
  const base = configured?.trim() || DEFAULT_API_BASE_URL;
  return base.replace(/\/+$/, "");
}

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly retryAfterSeconds: number | null;

  constructor(
    message: string,
    options: { status: number; code: string; retryAfterSeconds?: number | null },
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = options.status;
    this.code = options.code;
    this.retryAfterSeconds = options.retryAfterSeconds ?? null;
  }
}

function parseRetryAfter(headerValue: string | null): number | null {
  if (!headerValue) {
    return null;
  }
  const parsed = Number.parseInt(headerValue, 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
}

export async function apiPost<TResponse>(
  path: string,
  body: unknown,
  options?: { signal?: AbortSignal },
): Promise<TResponse> {
  const url = `${getApiBaseUrl()}${path}`;
  let response: Response;

  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(body),
      signal: options?.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ApiClientError(
      "Unable to reach the recommendation server. Check that the API is running.",
      { status: 0, code: "network_error" },
    );
  }

  const rawText = await response.text();
  let json: unknown = null;
  if (rawText) {
    try {
      json = JSON.parse(rawText);
    } catch {
      json = null;
    }
  }

  if (!response.ok) {
    const parsedError = ApiErrorBodySchema.safeParse(json);
    const retryAfterSeconds = parseRetryAfter(response.headers.get("retry-after"));

    if (parsedError.success) {
      throw new ApiClientError(parsedError.data.error.message, {
        status: response.status,
        code: parsedError.data.error.code,
        retryAfterSeconds,
      });
    }

    if (response.status === 422) {
      throw new ApiClientError("Please check your search query and location.", {
        status: 422,
        code: "validation_error",
      });
    }

    throw new ApiClientError(`Request failed (${response.status}). Please try again.`, {
      status: response.status,
      code: "http_error",
      retryAfterSeconds,
    });
  }

  return json as TResponse;
}
