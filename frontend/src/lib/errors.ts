import { ApiClientError } from "@/services/api-client";

/**
 * Extracts a safe, user-facing error message from unknown thrown values.
 * Avoids exposing internal stack traces or raw backend objects in the UI.
 */
export function getUserErrorMessage(
  error: unknown,
  fallback = "Something went wrong. Please try again."
): string {
  if (error instanceof ApiClientError) {
    return error.message || fallback;
  }
  if (error instanceof Error) {
    return error.message || fallback;
  }
  return fallback;
}

export function isUnauthorizedError(error: unknown): boolean {
  return error instanceof ApiClientError && error.status === 401;
}

export function isRateLimitError(error: unknown): boolean {
  return error instanceof ApiClientError && error.status === 429;
}
