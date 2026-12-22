import type { MvpItineraryDay, MvpItineraryItem } from "@/types/mvp";

const GOOGLE_MAPS_MAX_WAYPOINTS = 8; // origin + 8 waypoints + destination = 10 stops per segment

export const DAY_MARKER_COLORS = [
  "#203C34", // Forest Green (Day 1)
  "#D98C58", // Terracotta (Day 2)
  "#4A6B60", // Sage (Day 3)
  "#252A28", // Charcoal (Day 4)
  "#9B5A32", // Deep Terracotta (Day 5)
  "#2E5448", // Pine (Day 6)
  "#6B706C", // Warm Slate (Day 7)
] as const;

export function getDayMarkerColor(dayNumber: number): string {
  const idx = Math.max(0, (dayNumber - 1) % DAY_MARKER_COLORS.length);
  return DAY_MARKER_COLORS[idx];
}

export function hasValidCoords(item: Pick<MvpItineraryItem, "latitude" | "longitude">): boolean {
  return (
    typeof item.latitude === "number" &&
    typeof item.longitude === "number" &&
    Number.isFinite(item.latitude) &&
    Number.isFinite(item.longitude) &&
    item.latitude >= -90 &&
    item.latitude <= 90 &&
    item.longitude >= -180 &&
    item.longitude <= 180
  );
}

export function hasPhysicalLocation(
  item: Pick<MvpItineraryItem, "latitude" | "longitude" | "location_name">
): boolean {
  return hasValidCoords(item) || Boolean(item.location_name && item.location_name.trim().length > 0);
}

export function getLocationQuery(
  item: Pick<MvpItineraryItem, "latitude" | "longitude" | "location_name">,
  destinationName?: string
): string | null {
  if (hasValidCoords(item)) {
    return `${item.latitude},${item.longitude}`;
  }
  const name = item.location_name?.trim();
  if (!name) return null;
  if (destinationName && !name.toLowerCase().includes(destinationName.trim().toLowerCase())) {
    return `${name}, ${destinationName.trim()}`;
  }
  return name;
}

export function buildGoogleMapsSearchUrl(place: string): string {
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(place)}`;
}

export function buildGoogleMapsDirectionsUrl(destination: string, origin?: string | null): string {
  const base = `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(destination)}`;
  if (origin && origin.trim().length > 0) {
    return `${base}&origin=${encodeURIComponent(origin.trim())}`;
  }
  return base;
}

export interface RouteSegment {
  segmentNumber: number;
  label: string;
  stopsCount: number;
  url: string;
}

/**
 * Build valid multi-stop Google Maps directions URLs respecting waypoint limits.
 * Longer itineraries are split into overlapping segments (last stop of N = first of N+1).
 */
export function buildSegmentedRouteUrls(queries: string[]): RouteSegment[] {
  const unique = queries.map((q) => q.trim()).filter(Boolean);
  if (unique.length < 2) return [];

  const maxStopsPerSegment = GOOGLE_MAPS_MAX_WAYPOINTS + 2; // origin + waypoints + destination
  const segments: RouteSegment[] = [];
  let start = 0;
  let segNum = 1;

  while (start < unique.length - 1) {
    const end = Math.min(unique.length, start + maxStopsPerSegment);
    const slice = unique.slice(start, end);
    const origin = slice[0];
    const destination = slice[slice.length - 1];
    const waypoints = slice.slice(1, -1);

    let url = `https://www.google.com/maps/dir/?api=1&origin=${encodeURIComponent(
      origin
    )}&destination=${encodeURIComponent(destination)}`;
    if (waypoints.length > 0) {
      url += `&waypoints=${encodeURIComponent(waypoints.join("|"))}`;
    }
    segments.push({
      segmentNumber: segNum,
      label: unique.length <= maxStopsPerSegment ? "Open Route in Google Maps" : `Route Segment ${segNum}`,
      stopsCount: slice.length,
      url,
    });
    if (end >= unique.length) break;
    start = end - 1;
    segNum += 1;
  }

  return segments;
}

export interface MapStopGroup {
  key: string;
  dayNumber: number;
  locationName: string;
  query: string;
  latitude: number | null;
  longitude: number | null;
  hasCoords: boolean;
  items: MvpItineraryItem[];
}

/**
 * Group itinerary items by day + location (coordinates or normalized location_name)
 * so duplicate stops do not clutter the map with stacked markers.
 */
export function buildMapStops(
  days: MvpItineraryDay[],
  destinationName: string,
  filterDay: number | "all" = "all"
): MapStopGroup[] {
  const map = new Map<string, MapStopGroup>();

  for (const day of days) {
    if (filterDay !== "all" && day.day_number !== filterDay) continue;
    for (const item of day.items) {
      if (!hasPhysicalLocation(item)) continue;
      const coordsOk = hasValidCoords(item);
      const query = getLocationQuery(item, destinationName);
      if (!query) continue;

      const dedupeKey = coordsOk
        ? `c:${item.latitude!.toFixed(5)},${item.longitude!.toFixed(5)}`
        : `a:${(item.location_name ?? query).trim().toLowerCase()}`;

      const existing = map.get(dedupeKey);
      if (existing) {
        existing.items.push(item);
      } else {
        map.set(dedupeKey, {
          key: dedupeKey,
          dayNumber: day.day_number,
          locationName: item.location_name?.trim() || item.title,
          query,
          latitude: coordsOk ? item.latitude : null,
          longitude: coordsOk ? item.longitude : null,
          hasCoords: coordsOk,
          items: [item],
        });
      }
    }
  }

  return Array.from(map.values());
}

/**
 * Trigger Google Maps directions with optional browser geolocation ONLY after
 * the user explicitly clicks Navigate. If denied or unavailable, lets Google Maps
 * fall back to its own current-location detection.
 */
export function openDirectionsWithGeolocation(destinationQuery: string): void {
  const fallbackUrl = buildGoogleMapsDirectionsUrl(destinationQuery);
  if (typeof window === "undefined" || !("geolocation" in navigator)) {
    window.open(fallbackUrl, "_blank", "noopener,noreferrer");
    return;
  }

  navigator.geolocation.getCurrentPosition(
    (pos) => {
      const origin = `${pos.coords.latitude},${pos.coords.longitude}`;
      const url = buildGoogleMapsDirectionsUrl(destinationQuery, origin);
      window.open(url, "_blank", "noopener,noreferrer");
    },
    () => {
      window.open(fallbackUrl, "_blank", "noopener,noreferrer");
    },
    { timeout: 6000, maximumAge: 60000 }
  );
}
