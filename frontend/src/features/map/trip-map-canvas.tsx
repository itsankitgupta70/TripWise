"use client";

import { useEffect, useRef } from "react";
import "leaflet/dist/leaflet.css";
import { getDayMarkerColor, type MapStopGroup } from "@/lib/maps";

interface TripMapCanvasProps {
  stops: MapStopGroup[];
  selectedKey: string | null;
  onSelectStop: (key: string) => void;
}

export function TripMapCanvas({ stops, selectedKey, onSelectStop }: TripMapCanvasProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<import("leaflet").Map | null>(null);
  const layerRef = useRef<import("leaflet").LayerGroup | null>(null);

  useEffect(() => {
    let active = true;
    const init = async () => {
      if (!containerRef.current || mapRef.current) return;
      const L = await import("leaflet");
      if (!active || !containerRef.current || mapRef.current) return;

      const map = L.map(containerRef.current, {
        zoomControl: true,
        scrollWheelZoom: true,
      }).setView([20.5937, 78.9629], 5);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 19,
      }).addTo(map);

      mapRef.current = map;
      layerRef.current = L.layerGroup().addTo(map);

      // Trigger layout recalc after mount for Next.js flex/grid containers
      window.setTimeout(() => {
        map.invalidateSize();
      }, 150);
    };

    void init();
    return () => {
      active = false;
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        layerRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    let active = true;
    const renderMarkers = async () => {
      const map = mapRef.current;
      const layer = layerRef.current;
      if (!map || !layer) return;

      const L = await import("leaflet");
      if (!active) return;

      layer.clearLayers();
      const coordStops = stops.filter(
        (s) => s.hasCoords && s.latitude !== null && s.longitude !== null
      );
      if (coordStops.length === 0) return;

      const latLngs: Array<[number, number]> = [];
      coordStops.forEach((stop, index) => {
        const lat = stop.latitude as number;
        const lng = stop.longitude as number;
        latLngs.push([lat, lng]);
        const isSelected = stop.key === selectedKey;
        const color = getDayMarkerColor(stop.dayNumber);
        const size = isSelected ? 34 : 28;

        const icon = L.divIcon({
          className: "tripwise-map-marker",
          html: `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${color};color:#F5F2EB;border:${
            isSelected ? "3px solid #F5F2EB" : "2px solid #F5F2EB"
          };box-shadow:0 3px 10px rgba(0,0,0,0.28);display:flex;align-items:center;justify-content:center;font-family:Manrope,sans-serif;font-weight:700;font-size:${
            isSelected ? 13 : 11
          }px;">${index + 1}</div>`,
          iconSize: [size, size],
          iconAnchor: [size / 2, size / 2],
        });

        const marker = L.marker([lat, lng], { icon, title: stop.locationName });
        marker.on("click", () => onSelectStop(stop.key));
        marker.addTo(layer);
      });

      if (latLngs.length >= 2) {
        L.polyline(latLngs, {
          color: "#203C34",
          weight: 2.5,
          opacity: 0.65,
          dashArray: "6 6",
        }).addTo(layer);
      }

      if (latLngs.length === 1) {
        map.setView(latLngs[0], 14, { animate: true });
      } else {
        map.fitBounds(L.latLngBounds(latLngs), { padding: [44, 44], maxZoom: 15 });
      }
    };

    void renderMarkers();
    return () => {
      active = false;
    };
  }, [stops, selectedKey, onSelectStop]);

  return (
    <div
      ref={containerRef}
      aria-label="Interactive trip map"
      className="h-[440px] w-full rounded-xl border border-warm-gray-200 bg-ivory-muted lg:h-[560px]"
    />
  );
}
