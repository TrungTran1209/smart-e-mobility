import type { Hub } from "./api";
export function CampusMap({
  hubs,
  selected,
  select,
}: {
  hubs: Hub[];
  selected: string;
  select: (id: string) => void;
}) {
  const active = hubs.filter((h) => h.active);
  const lngs = active.map((h) => h.longitude);
  const lats = active.map((h) => h.latitude);
  const minLng = Math.min(...lngs),
    maxLng = Math.max(...lngs),
    minLat = Math.min(...lats),
    maxLat = Math.max(...lats);
  return (
    <div className="campus-map">
      <svg
        viewBox="0 0 760 330"
        role="img"
        aria-label="Sơ đồ vị trí tương đối các Hub trong khuôn viên"
      >
        <defs>
          <pattern id="map-grid" width="30" height="30" patternUnits="userSpaceOnUse">
            <path d="M30 0H0v30" fill="none" stroke="#dde8e1" strokeWidth=".65" />
          </pattern>
        </defs>
        <rect width="760" height="330" fill="#edf3ed" />
        <rect width="760" height="330" fill="url(#map-grid)" />
        <path
          d="M0 240 180 215 355 250 530 150 760 155M180 0l50 330M570 0l-40 330"
          stroke="#fff"
          strokeWidth="19"
          fill="none"
        />
        <path
          d="m0 240 180-25 175 35 175-100 230 5M180 0l50 330M570 0l-40 330"
          stroke="#d6dfd9"
          strokeWidth="1"
          fill="none"
        />
        <rect x="310" y="76" width="115" height="69" rx="8" fill="#d9e6db" />
        <rect x="615" y="220" width="70" height="60" rx="7" fill="#d9e6db" />
        <rect x="50" y="52" width="75" height="56" rx="7" fill="#d9e6db" />
        <text x="368" y="108" textAnchor="middle" className="map-landmark">
          KHU GIẢNG ĐƯỜNG
        </text>
        <text x="650" y="252" textAnchor="middle" className="map-landmark">
          CÂY XANH
        </text>
        {active.map((hub, i) => {
          const x = 100 + ((hub.longitude - minLng) / (maxLng - minLng || 1)) * 550;
          const y = 80 + ((maxLat - hub.latitude) / (maxLat - minLat || 1)) * 160;
          const chosen = selected === hub.id;
          const full = hub.capacity.capacity_warning;
          const labelY = i % 2 ? -50 : 24;
          return (
            <g
              key={hub.id}
              role="button"
              tabIndex={0}
              aria-label={`Chọn ${hub.name}`}
              onClick={() => select(hub.id)}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  select(hub.id);
                }
              }}
              className="map-marker"
              transform={`translate(${x} ${y})`}
            >
              <rect
                x="-80"
                y={labelY < 0 ? -53 : -20}
                width="160"
                height="80"
                rx="8"
                fill="transparent"
                pointerEvents="all"
              />
              {chosen && <circle r="27" fill="#0d8a7722" />}
              <circle
                r="15"
                fill={chosen ? "#087e6c" : "white"}
                stroke={chosen ? "#087e6c" : full ? "#d89237" : "#a6bcb3"}
                strokeWidth="2"
              />
              <text
                y="5"
                textAnchor="middle"
                fill={chosen ? "white" : "#224b40"}
                fontWeight="700"
                fontSize="13"
              >
                {i + 1}
              </text>
              <rect
                x="-77"
                y={labelY}
                width="154"
                height="29"
                rx="8"
                fill="white"
                stroke="#dce6e0"
              />
              <text
                y={labelY + 19}
                textAnchor="middle"
                fill="#203c34"
                fontSize="12"
                fontWeight="600"
              >
                {hub.name}
              </text>
            </g>
          );
        })}
        <text x="18" y="310" className="map-landmark">
          SƠ ĐỒ MINH HỌA · KHÔNG DÙNG CHỈ ĐƯỜNG
        </text>
      </svg>
      <div className="map-legend">
        <span>
          <i className="dot teal" />
          Hub đang chọn
        </span>
        <span>
          <i className="dot amber" />
          Sức chứa từ 80%
        </span>
      </div>
    </div>
  );
}
