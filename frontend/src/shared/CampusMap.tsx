import { useEffect, useMemo, useRef, useState } from "react";
import { number } from "./api";
import type { Hub } from "./api";

/* Minimal Leaflet runtime types (loaded via CDN in index.html) */
interface LeafletMap {
  setView(center: [number, number], zoom: number, opts?: { animate?: boolean }): LeafletMap;
  fitBounds(bounds: Array<[number, number]>, opts?: { padding?: [number, number]; maxZoom?: number }): LeafletMap;
  zoomIn(): LeafletMap;
  zoomOut(): LeafletMap;
  remove(): void;
}
interface LeafletLayer {
  addTo(map: LeafletMap): this;
  remove(): void;
}
interface LeafletMarker extends LeafletLayer {
  bindPopup(html: string, opts?: { maxWidth?: number; offset?: [number, number] }): LeafletMarker;
  openPopup(): LeafletMarker;
  on(event: string, handler: () => void): LeafletMarker;
}
interface LeafletStatic {
  map(el: HTMLElement, opts?: Record<string, unknown>): LeafletMap;
  tileLayer(url: string, opts?: Record<string, unknown>): LeafletLayer;
  divIcon(opts: Record<string, unknown>): unknown;
  marker(latlng: [number, number], opts?: Record<string, unknown>): LeafletMarker;
  circle(latlng: [number, number], opts?: Record<string, unknown>): LeafletLayer;
}

declare global {
  interface Window {
    L?: LeafletStatic;
  }
}

interface UserLoc {
  lat: number;
  lng: number;
  accuracy?: number;
  simulated?: boolean;
}

function haversineMeters(lat1: number, lng1: number, lat2: number, lng2: number) {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const R = 6371000;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatDistance(meters: number) {
  if (meters < 1000) return `${Math.round(meters)} m`;
  return `${(meters / 1000).toFixed(1)} km`;
}

function escapeHtml(text: string) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function popupHtml(hub: Hub, distanceMeters?: number) {
  const util = Math.round(hub.capacity.effective_utilization_percent ?? 0);
  const barColor = !hub.active
    ? "#64748b"
    : hub.capacity.capacity_warning
      ? "#d97706"
      : "#0d9488";
  const statusText = !hub.active
    ? "Tạm ngưng"
    : hub.capacity.capacity_warning
      ? `Sắp đầy (${util}%)`
      : `Sẵn sàng (${util}%)`;
  const distLine =
    distanceMeters !== undefined
      ? `<div style="font-size:12px;color:var(--green);font-weight:600;margin-bottom:8px;">Cách vị trí của bạn ~${formatDistance(distanceMeters)}</div>`
      : "";
  return `
    <div>
      <div class="hub-popup-title">${escapeHtml(hub.name)}</div>
      <div class="hub-popup-addr">${escapeHtml(hub.address)}</div>
      ${distLine}
      <div class="hub-popup-grid">
        <div class="hub-popup-stat">
          <span>Chỗ có xe</span>
          <strong>${hub.capacity.occupied}/${hub.capacity.usable_capacity}</strong>
        </div>
        <div class="hub-popup-stat">
          <span>Trống trả xe</span>
          <strong>${hub.capacity.spaces_available_for_return}</strong>
        </div>
      </div>
      <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:5px;">
        <span style="color:var(--muted)">Trạng thái</span>
        <strong style="color:${barColor}">${statusText}</strong>
      </div>
      <div class="hub-popup-bar">
        <i style="width:${Math.min(100, Math.max(0, util))}%;background:${barColor}"></i>
      </div>
    </div>
  `;
}

const OSM_TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";

export function CampusMap({
  hubs,
  selected,
  select,
}: {
  hubs: Hub[];
  selected: string;
  select: (id: string) => void;
}) {
  const mapHostRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<LeafletMap | null>(null);
  const tileRef = useRef<LeafletLayer | null>(null);
  const markersRef = useRef<Map<string, LeafletMarker>>(new Map());
  const userLayersRef = useRef<LeafletLayer[]>([]);
  const selectRef = useRef(select);
  selectRef.current = select;

  const hasLeaflet = typeof window !== "undefined" && Boolean(window.L);
  const [svgZoom, setSvgZoom] = useState(1);
  const [svgPopup, setSvgPopup] = useState<string | null>(selected);
  const [userLoc, setUserLoc] = useState<UserLoc | null>(null);
  const [locating, setLocating] = useState(false);
  const [locError, setLocError] = useState("");

  const chosenHub = hubs.find((h) => h.id === selected) ?? hubs[0];

  const nearestHub = useMemo(() => {
    if (!userLoc) return null;
    const activeHubs = hubs.filter((h) => h.active);
    if (!activeHubs.length) return null;
    let best = activeHubs[0];
    let bestDist = haversineMeters(userLoc.lat, userLoc.lng, best.latitude, best.longitude);
    for (const h of activeHubs.slice(1)) {
      const d = haversineMeters(userLoc.lat, userLoc.lng, h.latitude, h.longitude);
      if (d < bestDist) {
        best = h;
        bestDist = d;
      }
    }
    return { hub: best, distance: bestDist };
  }, [userLoc, hubs]);

  /* Initialize Leaflet map once */
  useEffect(() => {
    const L = window.L;
    if (!L || !mapHostRef.current || mapRef.current) return;

    const map = L.map(mapHostRef.current, {
      zoomControl: false,
      scrollWheelZoom: true,
      attributionControl: false,
    }).setView([10.8785, 106.7965], 15);

    tileRef.current = L.tileLayer(OSM_TILE_URL, {
      maxZoom: 19,
    }).addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      tileRef.current = null;
      markersRef.current.clear();
      userLayersRef.current = [];
    };
  }, []);

  /* Sync hub markers & popups whenever hubs, selected, or userLoc changes */
  useEffect(() => {
    const L = window.L;
    const map = mapRef.current;
    if (!L || !map) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current.clear();

    hubs.forEach((hub) => {
      const util = Math.round(hub.capacity.effective_utilization_percent ?? 0);
      const isSelected = hub.id === selected;
      const classes = [
        "hub-pin",
        isSelected ? "selected" : "",
        hub.capacity.capacity_warning ? "warning" : "",
        !hub.active ? "inactive" : "",
      ]
        .filter(Boolean)
        .join(" ");

      const icon = L.divIcon({
        className: "hub-pin-wrap",
        html: `<div class="${classes}"><span class="hub-pin-dot">${hub.active ? `${util}%` : "Off"}</span><span class="hub-pin-label">${escapeHtml(hub.name)}</span></div>`,
        iconSize: [0, 0],
        iconAnchor: [0, 0],
      });

      const dist = userLoc
        ? haversineMeters(userLoc.lat, userLoc.lng, hub.latitude, hub.longitude)
        : undefined;

      const marker = L.marker([hub.latitude, hub.longitude], { icon })
        .addTo(map)
        .bindPopup(popupHtml(hub, dist), { maxWidth: 270, offset: [0, -14] });

      marker.on("click", () => {
        selectRef.current(hub.id);
      });

      markersRef.current.set(hub.id, marker);
    });
  }, [hubs, selected, userLoc]);

  /* Pan/open popup when selected hub changes */
  useEffect(() => {
    const map = mapRef.current;
    const activeMarker = markersRef.current.get(selected);
    const activeHub = hubs.find((h) => h.id === selected);
    if (map && activeMarker && activeHub) {
      map.setView([activeHub.latitude, activeHub.longitude], 15, { animate: true });
      activeMarker.openPopup();
    }
  }, [selected, hubs]);

  /* Render current user location marker + accuracy ring */
  useEffect(() => {
    const L = window.L;
    const map = mapRef.current;
    userLayersRef.current.forEach((layer) => layer.remove());
    userLayersRef.current = [];
    if (!L || !map || !userLoc) return;

    const ring = L.circle([userLoc.lat, userLoc.lng], {
      radius: Math.min(Math.max(userLoc.accuracy ?? 80, 40), 300),
      color: "#2563eb",
      fillColor: "#3b82f6",
      fillOpacity: 0.12,
      weight: 1.5,
    }).addTo(map);

    const icon = L.divIcon({
      className: "hub-pin-wrap",
      html: `<div class="user-loc-pin" title="Vị trí hiện tại"></div>`,
      iconSize: [0, 0],
      iconAnchor: [0, 0],
    });

    const title = userLoc.simulated ? "Vị trí mẫu trong ĐHQG-HCM" : "Vị trí hiện tại của bạn";
    const nearLine = nearestHub
      ? `<div style="font-size:12px;color:var(--green);font-weight:600;margin-top:4px;">Gần nhất: ${escapeHtml(nearestHub.hub.name)} (~${formatDistance(nearestHub.distance)})</div>`
      : "";

    const pin = L.marker([userLoc.lat, userLoc.lng], { icon })
      .addTo(map)
      .bindPopup(
        `<div><div class="hub-popup-title">${title}</div><div class="hub-popup-addr">${userLoc.lat.toFixed(5)}, ${userLoc.lng.toFixed(5)}</div>${nearLine}</div>`,
        { offset: [0, -10] },
      );

    userLayersRef.current = [ring, pin];

    /* Zoom map around current location (include nearest hub if within 5km) */
    if (nearestHub && nearestHub.distance <= 5000) {
      map.fitBounds(
        [
          [userLoc.lat, userLoc.lng],
          [nearestHub.hub.latitude, nearestHub.hub.longitude],
        ],
        { padding: [60, 60], maxZoom: 16 },
      );
    } else {
      map.setView([userLoc.lat, userLoc.lng], 16, { animate: true });
    }
    pin.openPopup();
  }, [userLoc, nearestHub]);

  const locateMe = () => {
    setLocError("");
    if (!navigator.geolocation) {
      setLocError("Trình duyệt không hỗ trợ định vị.");
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        setUserLoc({
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
          accuracy: pos.coords.accuracy,
          simulated: false,
        });
      },
      (err) => {
        setLocating(false);
        if (err.code === 1) {
          setLocError("Bạn chưa cấp quyền vị trí. Có thể dùng vị trí mẫu ĐHQG.");
        } else {
          setLocError("Không lấy được GPS hiện tại. Có thể dùng vị trí mẫu ĐHQG.");
        }
      },
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 30000 },
    );
  };

  const useCampusSampleLocation = () => {
    setLocError("");
    setUserLoc({
      lat: 10.8788,
      lng: 106.7985,
      accuracy: 90,
      simulated: true,
    });
  };

  const fitAll = () => {
    if (mapRef.current && hubs.length) {
      const points: Array<[number, number]> = hubs.map((h) => [h.latitude, h.longitude]);
      if (userLoc && nearestHub && nearestHub.distance <= 10000) {
        points.push([userLoc.lat, userLoc.lng]);
      }
      mapRef.current.fitBounds(points, { padding: [44, 44], maxZoom: 16 });
    } else {
      setSvgZoom(1);
    }
  };

  /* Offline SVG fallback coordinates */
  const active = hubs.filter((h) => h.active);
  const lngs = active.map((h) => h.longitude);
  const lats = active.map((h) => h.latitude);
  const minLng = Math.min(...lngs);
  const maxLng = Math.max(...lngs);
  const minLat = Math.min(...lats);
  const maxLat = Math.max(...lats);

  const selectedDistance =
    userLoc && chosenHub
      ? haversineMeters(userLoc.lat, userLoc.lng, chosenHub.latitude, chosenHub.longitude)
      : null;

  return (
    <div className="campus-map">
      <div className="map-stage">
        {hasLeaflet ? (
          <div ref={mapHostRef} className="leaflet-map-host" />
        ) : (
          <svg
            viewBox="0 0 760 360"
            style={{ width: "100%", height: "100%", display: "block" }}
            role="img"
            aria-label="Sơ đồ vị trí các Hub trong khuôn viên"
          >
            <g transform={`translate(380 180) scale(${svgZoom}) translate(-380 -180)`}>
              <rect width="760" height="360" fill="var(--surface-subtle)" />
              {active.map((hub, i) => {
                const x = 95 + ((hub.longitude - minLng) / (maxLng - minLng || 1)) * 570;
                const y = 70 + ((maxLat - hub.latitude) / (maxLat - minLat || 1)) * 210;
                const chosen = selected === hub.id;
                const util = Math.round(hub.capacity.effective_utilization_percent ?? 0);
                const labelY = i % 2 ? -48 : 24;
                return (
                  <g
                    key={hub.id}
                    role="button"
                    tabIndex={0}
                    onClick={() => {
                      select(hub.id);
                      setSvgPopup(hub.id);
                    }}
                    className="map-marker"
                    transform={`translate(${x} ${y})`}
                  >
                    {chosen && <circle r="26" fill="rgba(13, 148, 136, 0.22)" />}
                    <circle
                      r="17"
                      fill={chosen ? "#0d9488" : "var(--surface)"}
                      stroke={chosen ? "#0d9488" : hub.capacity.capacity_warning ? "#d97706" : "#64748b"}
                      strokeWidth="2.5"
                    />
                    <text
                      y="4.5"
                      textAnchor="middle"
                      fill={chosen ? "#ffffff" : "var(--ink)"}
                      fontWeight="700"
                      fontSize="11"
                    >
                      {util}%
                    </text>
                    <rect
                      x="-76"
                      y={labelY}
                      width="152"
                      height="28"
                      rx="8"
                      fill="var(--surface)"
                      stroke={chosen ? "#0d9488" : "var(--line-strong)"}
                    />
                    <text
                      y={labelY + 18}
                      textAnchor="middle"
                      fill="var(--ink)"
                      fontSize="11.5"
                      fontWeight="600"
                    >
                      {hub.name}
                    </text>
                  </g>
                );
              })}
            </g>
          </svg>
        )}

        {(locError || nearestHub) && (
          <div className="map-loc-banner">
            {locError ? (
              <>
                <span style={{ color: "var(--amber)", fontWeight: 600 }}>{locError}</span>
                <button type="button" className="map-loc-btn" onClick={useCampusSampleLocation}>
                  Dùng vị trí mẫu ĐHQG
                </button>
              </>
            ) : (
              nearestHub && (
                <>
                  <span>
                    Gần bạn nhất: <strong>{nearestHub.hub.name}</strong> (~
                    {formatDistance(nearestHub.distance)})
                  </span>
                  {nearestHub.hub.id !== selected && (
                    <button
                      type="button"
                      className="map-loc-btn"
                      onClick={() => select(nearestHub.hub.id)}
                    >
                      Chọn Hub này
                    </button>
                  )}
                </>
              )
            )}
          </div>
        )}

        <div className="map-controls" aria-label="Điều khiển bản đồ">
          <button
            type="button"
            className="map-ctrl-btn"
            title="Phóng to"
            aria-label="Phóng to"
            onClick={() => (mapRef.current ? mapRef.current.zoomIn() : setSvgZoom((z) => Math.min(2.2, z + 0.25)))}
          >
            +
          </button>
          <button
            type="button"
            className="map-ctrl-btn"
            title="Thu nhỏ"
            aria-label="Thu nhỏ"
            onClick={() => (mapRef.current ? mapRef.current.zoomOut() : setSvgZoom((z) => Math.max(0.75, z - 0.25)))}
          >
            −
          </button>
          <button
            type="button"
            className="map-ctrl-btn"
            title="Định vị vị trí hiện tại và zoom xung quanh"
            aria-label="Vị trí của tôi"
            disabled={locating}
            onClick={locateMe}
          >
            {locating ? "Đang tìm…" : "Vị trí tôi"}
          </button>
          <button
            type="button"
            className="map-ctrl-btn"
            title="Xem toàn bộ các Hub"
            aria-label="Xem toàn bộ các Hub"
            onClick={fitAll}
          >
            Toàn khu
          </button>
        </div>

        {!hasLeaflet && svgPopup && chosenHub && (
          <div
            style={{
              position: "absolute",
              left: 14,
              bottom: 14,
              zIndex: 400,
              background: "var(--surface)",
              border: "1px solid var(--line-strong)",
              borderRadius: 12,
              padding: "12px 14px",
              boxShadow: "var(--shadow-lg)",
              maxWidth: 260,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
              <strong style={{ fontSize: 14 }}>{chosenHub.name}</strong>
              <button
                type="button"
                style={{ border: 0, background: "none", color: "var(--muted)", cursor: "pointer" }}
                onClick={() => setSvgPopup(null)}
              >
                ✕
              </button>
            </div>
            <p className="small muted">{chosenHub.address}</p>
            <p className="small" style={{ marginTop: 6 }}>
              Có xe: <strong>{chosenHub.capacity.occupied}/{chosenHub.capacity.usable_capacity}</strong> · Trống trả:{" "}
              <strong>{chosenHub.capacity.spaces_available_for_return}</strong>
            </p>
          </div>
        )}
      </div>

      {chosenHub && (
        <div className="map-summary-bar">
          <div>
            <strong>{chosenHub.name}</strong>
            <span className="muted"> · {chosenHub.address}</span>
            {selectedDistance !== null && (
              <span style={{ color: "var(--green)", fontWeight: 600 }}>
                {" "}
                · Cách bạn ~{formatDistance(selectedDistance)}
              </span>
            )}
          </div>
          <div className="map-summary-stats">
            <span>
              Chỗ có xe:{" "}
              <strong>
                {chosenHub.capacity.occupied}/{chosenHub.capacity.usable_capacity}
              </strong>
            </span>
            <span>
              Trống trả xe: <strong>{chosenHub.capacity.spaces_available_for_return}</strong>
            </span>
            <span
              className={`badge ${chosenHub.capacity.capacity_warning ? "warm" : "good"}`}
            >
              <i />
              {number(chosenHub.capacity.effective_utilization_percent, 0)}% sử dụng
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
