import { expect, test } from "@playwright/test";

const tripId = "itinerary-e2e";
const trip = {
  id: tripId,
  title: "Eight Day Test Trip",
  origin_city: "Delhi",
  destination_name: "Jaipur",
  start_date: "2027-02-14",
  end_date: "2027-02-21",
  traveler_count: 3,
  total_budget: "100000.00",
  currency: "INR",
  pace: "balanced",
  dietary_preferences: [],
  interests: [],
  status: "planned",
  created_at: "2027-01-01T00:00:00Z",
  updated_at: "2027-01-01T00:00:00Z",
  image_url: null,
  latest_budget: {
    id: "budget-e2e",
    trip_id: tripId,
    currency: "INR",
    target_budget: "100000.00",
    transport_total: "1200.00",
    accommodation_total: "6300.00",
    food_total: "6000.00",
    activities_total: "2400.00",
    contingency_total: "795.00",
    grand_total: "16695.00",
    variance: "83305.00",
    per_person_total: "5565.00",
    status: "within_budget",
    version: 1,
    calculated_at: "2027-01-01T00:00:00Z",
  },
  latest_agent_run: null,
  days: Array.from({ length: 8 }, (_, index) => {
    const dayNumber = index + 1;
    return {
      id: `day-${dayNumber}`,
      day_number: dayNumber,
      calendar_date: `2027-02-${String(14 + index).padStart(2, "0")}`,
      theme_title: `Day ${dayNumber} schedule`,
      notes: null,
      items:
        dayNumber === 4
          ? []
          : [
              ...(dayNumber === 1
                ? [
                    {
                      id: "transport-selected",
                      day_id: "day-1",
                      sort_order: 0,
                      category: "transport",
                      title: "Budget Rail",
                      description: "Selected outbound option.",
                      start_time: "08:30:00",
                      duration_minutes: 60,
                      location_name: "Jaipur Junction",
                      latitude: null,
                      longitude: null,
                      unit_cost: "400.00",
                      quantity: 3,
                      total_cost: "1200.00",
                      cost_tier: "budget",
                      provenance: "web_researched",
                      source_url: null,
                      is_locked: false,
                      allocation_scope: "daily",
                      is_selected: true,
                      check_in_date: null,
                      check_out_date: null,
                      stay_nights: null,
                    },
                    {
                      id: "transport-alternative",
                      day_id: "day-1",
                      sort_order: 1,
                      category: "transport",
                      title: "Intercity Bus",
                      description: "Alternative outbound option.",
                      start_time: "08:30:00",
                      duration_minutes: 90,
                      location_name: "Jaipur Bus Stand",
                      latitude: null,
                      longitude: null,
                      unit_cost: "700.00",
                      quantity: 3,
                      total_cost: "2100.00",
                      cost_tier: "budget",
                      provenance: "estimated",
                      source_url: null,
                      is_locked: false,
                      allocation_scope: "daily",
                      is_selected: false,
                      check_in_date: null,
                      check_out_date: null,
                      stay_nights: null,
                    },
                  ]
                : []),
              {
                id: `activity-${dayNumber}`,
                day_id: `day-${dayNumber}`,
                sort_order: 2,
                category: "activity",
                title: `Day ${dayNumber} activity`,
                description: `Persisted activity for day ${dayNumber}.`,
                start_time: "10:00:00",
                duration_minutes: 60,
                location_name: "Jaipur",
                latitude: null,
                longitude: null,
                unit_cost: "100.00",
                quantity: 3,
                total_cost: "300.00",
                cost_tier: "budget",
                provenance: "estimated",
                source_url: null,
                is_locked: false,
                allocation_scope: "daily",
                is_selected: true,
                check_in_date: null,
                check_out_date: null,
                stay_nights: null,
              },
            ],
    };
  }),
};

const budgetBreakdown = {
  trip_id: tripId,
  traveler_count: 3,
  latest: trip.latest_budget,
  daily_total: "9600.00",
  trip_level_total: "6300.00",
  by_day: trip.days.map((day) => ({
    day_number: day.day_number,
    theme_title: day.theme_title,
    total: day.items.length === 0 ? "0.00" : "300.00",
    item_count: day.items.length,
  })),
  by_category: [],
  swap_history: [],
  warnings: [],
};

test("day tabs show their own items and budget navigation preserves day selection", async ({
  page,
}) => {
  await page.route(`**/api/v1/trips/${tripId}`, (route) =>
    route.fulfill({ json: trip })
  );
  await page.route(`**/api/v1/trips/${tripId}/budget`, (route) =>
    route.fulfill({ json: budgetBreakdown })
  );
  await page.route(`**/api/v1/trips/${tripId}/items/*`, async (route) => {
    if (route.request().method() !== "PATCH") {
      await route.continue();
      return;
    }

    const updatedTrip = structuredClone(trip);
    const selectedItemId = route.request().url().split("/").at(-1);
    for (const day of updatedTrip.days) {
      for (const item of day.items) {
        if (item.category === "transport") {
          item.is_selected = item.id === selectedItemId;
        }
      }
    }
    await route.fulfill({ json: updatedTrip });
  });

  await page.goto(`/trips/${tripId}`);
  await expect(page.getByText("Day 1 activity")).toBeVisible();
  await expect(page.getByText("Day 2 activity")).not.toBeVisible();
  await page.getByRole("button", { name: "Select", exact: true }).click();
  await expect(page.getByText("Selected · included in budget")).toBeVisible();
  await expect(page.getByText("Alternative · not budgeted")).toBeVisible();

  for (const dayNumber of [2, 3, 8]) {
    await page.getByRole("button", { name: `Day ${dayNumber}`, exact: true }).click();
    await expect(page.getByText(`Day ${dayNumber} activity`)).toBeVisible();
    await expect(page.getByText("Day 1 activity")).not.toBeVisible();
  }

  await page.getByRole("button", { name: "Day 4", exact: true }).click();
  await expect(page.getByText("No itinerary items for Day 4")).toBeVisible();
  await expect(page.getByText("Day 4 activity")).not.toBeVisible();

  await page.getByRole("button", { name: "Day 2", exact: true }).click();
  await page.getByRole("link", { name: /Budget Explorer/ }).click();
  await expect(
    page.getByRole("heading", { name: "Budget Explorer" })
  ).toBeVisible();
  await expect(page.getByText(/Daily expenses:/)).toBeVisible();

  await page.getByRole("link", { name: "Back to Itinerary" }).click();
  await page.getByRole("button", { name: "Day 2", exact: true }).click();
  await expect(page.getByText("Day 2 activity")).toBeVisible();
});
