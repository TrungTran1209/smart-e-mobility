import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { number } from "./api";
import type { Hub } from "./api";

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
  const mapRef = useRef<L.Map | null>(null);
  const tileRef = useRef<L.TileLayer | null>(null);
  const markersRef = useRef<Map<string, L.Marker>>(new Map());
  const userLayersRef = useRef<L.Layer[]>([]);
  const selectRef = useRef(select);
  selectRef.current = select;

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
    if (!mapHostRef.current || mapRef.current) return;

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
    const map = mapRef.current;
    if (!map) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current.clear();

    hubs.forEach((hub) => {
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
        html: `<div class="${classes}" title="${escapeHtml(hub.name)}"><span class="hub-pin-dot"></span><span class="hub-pin-label">${escapeHtml(hub.name)}</span></div>`,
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
    const map = mapRef.current;
    userLayersRef.current.forEach((layer) => layer.remove());
    userLayersRef.current = [];
    if (!map || !userLoc) return;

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
    }
  };

  const selectedDistance =
    userLoc && chosenHub
      ? haversineMeters(userLoc.lat, userLoc.lng, chosenHub.latitude, chosenHub.longitude)
      : null;

  return (
    <div className="campus-map">
      <div className="map-stage">
        <div ref={mapHostRef} className="leaflet-map-host" />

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
            onClick={() => mapRef.current?.zoomIn()}
          >
            +
          </button>
          <button
            type="button"
            className="map-ctrl-btn"
            title="Thu nhỏ"
            aria-label="Thu nhỏ"
            onClick={() => mapRef.current?.zoomOut()}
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
