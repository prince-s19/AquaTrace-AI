"use client";

import L from "leaflet";
import { useEffect, useMemo } from "react";
import { Circle, MapContainer, Marker, Rectangle, TileLayer, Tooltip, useMap } from "react-leaflet";
import {
  CATEGORY_STYLES,
  formatScore,
  intervalWidth,
  markerSvgData,
} from "@/lib/format";
import type { ResultRecord, SiteFeature, WebConfig } from "@/lib/types";

interface CoastalMapCanvasProps {
  features: SiteFeature[];
  recordsBySite: Map<string, ResultRecord>;
  selectedSiteId: string | null;
  onSelectSite: (siteId: string) => void;
  showSites: boolean;
  showSurface: boolean;
  webConfig: WebConfig;
}

function FitAllSitesBounds({ features }: { features: SiteFeature[] }) {
  const map = useMap();
  useEffect(() => {
    if (features.length === 0) return;
    const bounds = L.latLngBounds(
      features.map((f) => [f.geometry.coordinates[1], f.geometry.coordinates[0]] as [number, number]),
    );
    map.fitBounds(bounds, { padding: [26, 26], maxZoom: 7 });
  }, [map, features.length]);
  return null;
}

function scoreToPreviewColor(score: number, p25: number, p50: number, p75: number): string {
  if (score < p25) return "#1B6E8C";
  if (score < p50) return "#8A5B00";
  if (score < p75) return "#B5400B";
  return "#8F1D2C";
}

export default function CoastalMapCanvas({
  features,
  recordsBySite,
  selectedSiteId,
  onSelectSite,
  showSites,
  showSurface,
  webConfig,
}: CoastalMapCanvasProps) {
  const idwCells = useMemo(() => {
    if (!showSurface) return [];
    const scoredPoints = features
      .map((f) => {
        const rec = recordsBySite.get(f.properties.site_id);
        if (!rec || rec.score === null) return null;
        return {
          lon: f.geometry.coordinates[0],
          lat: f.geometry.coordinates[1],
          score: rec.score,
        };
      })
      .filter((x): x is { lon: number; lat: number; score: number } => x !== null);
    if (scoredPoints.length < 3) return [];

    const vals = scoredPoints.map((p) => p.score).sort((a, b) => a - b);
    const q = (frac: number) => vals[Math.min(vals.length - 1, Math.floor(frac * vals.length))];
    const p25 = q(0.25);
    const p50 = q(0.5);
    const p75 = q(0.75);

    const cells: { bounds: [[number, number], [number, number]]; color: string }[] = [];
    const step = 0.7;
    for (let lat = 8.2; lat < 22.4; lat += step) {
      for (let lon = 77.8; lon < 89.2; lon += step) {
        const cLat = lat + step / 2;
        const cLon = lon + step / 2;
        let minDist2 = Infinity;
        let wSum = 0;
        let vSum = 0;
        for (const pt of scoredPoints) {
          const dLat = cLat - pt.lat;
          const dLon = cLon - pt.lon;
          const d2 = dLat * dLat + dLon * dLon;
          if (d2 < minDist2) minDist2 = d2;
          const w = 1 / Math.max(d2, 0.04);
          wSum += w;
          vSum += w * pt.score;
        }
        if (minDist2 > 4.84) continue;
        cells.push({
          bounds: [
            [lat, lon],
            [lat + step, lon + step],
          ],
          color: scoreToPreviewColor(vSum / wSum, p25, p50, p75),
        });
      }
    }
    return cells;
  }, [features, recordsBySite, showSurface]);

  return (
    <MapContainer
      center={webConfig.default_map_center}
      zoom={webConfig.default_map_zoom}
      scrollWheelZoom={false}
      style={{ width: "100%", height: "100%" }}
      aria-label="Coastal risk map of 24 Bay of Bengal sites"
    >
      <FitAllSitesBounds features={features} />
      <TileLayer
        url={process.env.NEXT_PUBLIC_MAP_TILE_URL || webConfig.osm_tile_url}
        attribution={webConfig.osm_attribution_text}
      />

      {showSurface &&
        idwCells.map((cell, idx) => (
          <Rectangle
            key={idx}
            bounds={cell.bounds}
            pathOptions={{
              stroke: false,
              fillColor: cell.color,
              fillOpacity: 0.22,
            }}
            interactive={false}
          />
        ))}

      {showSites &&
        features.map((feat) => {
          const id = feat.properties.site_id;
          const [lon, lat] = feat.geometry.coordinates;
          const rec = recordsBySite.get(id);
          const category = rec?.category ?? "UNSCORED";
          const grade = rec?.evidence_grade ?? feat.properties.evidence_grade;
          const width = intervalWidth(rec?.interval_low ?? null, rec?.interval_high ?? null);
          const ringRadiusMeters = width !== null ? Math.round(14000 + width * 340000) : 0;
          const st = CATEGORY_STYLES[category];
          const isSelected = id === selectedSiteId;

          const icon = L.divIcon({
            className: "at-marker-btn",
            html: `<div style="transform:${isSelected ? "scale(1.18)" : "scale(1)"};filter:${
              isSelected ? "drop-shadow(0 0 4px #0b6270)" : "none"
            }">${markerSvgData(category, grade)}</div>`,
            iconSize: [28, 28],
            iconAnchor: [14, 14],
          });

          return (
            <div key={id}>
              {ringRadiusMeters > 0 && (
                <Circle
                  center={[lat, lon]}
                  radius={ringRadiusMeters}
                  pathOptions={{
                    color: st.color,
                    weight: isSelected ? 2 : 1,
                    opacity: isSelected ? 0.85 : 0.42,
                    fillColor: st.color,
                    fillOpacity: 0.08,
                    dashArray: category === "UNSCORED" ? "4 4" : undefined,
                  }}
                  interactive={false}
                />
              )}
              <Marker
                position={[lat, lon]}
                icon={icon}
                keyboard
                title={`${feat.properties.name}: ${st.label}, Grade ${grade}, score ${formatScore(
                  rec?.score,
                )}`}
                alt={`${feat.properties.name} (${st.label}, Grade ${grade})`}
                eventHandlers={{
                  click: () => onSelectSite(id),
                  keydown: (ev) => {
                    const key = (ev.originalEvent as KeyboardEvent).key;
                    if (key === "Enter" || key === " ") {
                      ev.originalEvent.preventDefault();
                      onSelectSite(id);
                    }
                  },
                }}
              >
                <Tooltip direction="top" offset={[0, -14]}>
                  <span>
                    <strong>{feat.properties.name}</strong> — {st.symbol} {st.label} (Grade {grade},{" "}
                    {formatScore(rec?.score)})
                  </span>
                </Tooltip>
              </Marker>
            </div>
          );
        })}
    </MapContainer>
  );
}
