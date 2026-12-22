import { apiRequest } from "@/services/api-client";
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
    payload: { title?: string; unit_cost?: number; quantity?: number; is_locked?: boolean }
  ) =>
    apiRequest<MvpTripDetail>(`/trips/${tripId}/items/${itemId}`, {
      method: "PATCH",
      body: payload,
    }),
  deleteItem: (tripId: string, itemId: string) =>
    apiRequest<MvpTripDetail>(`/trips/${tripId}/items/${itemId}`, {
      method: "DELETE",
    }),
};
