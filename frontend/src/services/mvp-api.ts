import { apiRequest, ApiClientError } from "@/services/api-client";
import { env } from "@/lib/env";
import type {
  CreateTripPayload,
  MvpBudgetBreakdown,
  MvpBudgetEstimate,
  MvpDestination,
  MvpTripDetail,
  MvpTripSummary,
} from "@/types/mvp";

export const mvpApi = {
  listDestinations: () => apiRequest<MvpDestination[]>("/destinations"),
  listTrips: () => apiRequest<MvpTripSummary[]>("/trips"),
  createTrip: (payload: CreateTripPayload) =>
    apiRequest<MvpTripDetail>("/trips", { method: "POST", body: payload }),
  getTrip: (tripId: string) => apiRequest<MvpTripDetail>(`/trips/${tripId}`),
  deleteTrip: (tripId: string) =>
    apiRequest<void>(`/trips/${tripId}`, { method: "DELETE" }),
  planTrip: (tripId: string) =>
    apiRequest<MvpTripDetail>(`/trips/${tripId}/plan`, { method: "POST" }),
  getBudget: (tripId: string) =>
    apiRequest<MvpBudgetBreakdown>(`/trips/${tripId}/budget`),
  recalculateBudget: (
    tripId: string,
    payload: { target_budget?: number; contingency_percent?: number }
  ) =>
    apiRequest<MvpBudgetEstimate>(`/trips/${tripId}/budget/recalculate`, {
      method: "POST",
      body: payload,
    }),
  updateItem: (
    tripId: string,
    itemId: string,
    payload: {
      title?: string;
      unit_cost?: number;
      quantity?: number;
      is_locked?: boolean;
      is_selected?: boolean;
    }
  ) =>
    apiRequest<MvpTripDetail>(`/trips/${tripId}/items/${itemId}`, {
      method: "PATCH",
      body: payload,
    }),
  deleteItem: (tripId: string, itemId: string) =>
    apiRequest<MvpTripDetail>(`/trips/${tripId}/items/${itemId}`, {
      method: "DELETE",
    }),
  downloadTravelGuidePdf: async (tripId: string, titleHint?: string): Promise<string> => {
    const response = await fetch(`${env.apiUrl}/trips/${tripId}/export/pdf`, {
      method: "GET",
      credentials: "include",
    });

    if (!response.ok) {
      let message = `PDF export failed (HTTP ${response.status})`;
      try {
        const body = (await response.json()) as { detail?: string; error?: { message?: string } };
        message = body?.error?.message ?? body?.detail ?? message;
      } catch {
        // Leave fallback HTTP message
      }
      throw new ApiClientError(response.status, "PDF_EXPORT_ERROR", message);
    }

    const blob = await response.blob();
    const disposition = response.headers.get("content-disposition") ?? "";
    const match = /filename\*?=(?:UTF-8''|")?([^";\n]+)"?/i.exec(disposition);
    const safeTitle = (titleHint ?? "tripwise-itinerary")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "");
    const filename = match?.[1]
      ? decodeURIComponent(match[1].trim())
      : `${safeTitle || "tripwise"}-travel-guide.pdf`;

    const objectUrl = URL.createObjectURL(blob);
    try {
      const anchor = document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = filename;
      anchor.rel = "noopener";
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
    } finally {
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
    }
    return filename;
  },
};
