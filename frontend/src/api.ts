const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export type Hub = {
  id: string;
  name: string;
  address: string;
  latitude: number;
  longitude: number;
  active: boolean;
  total_spaces: number;
  usable_capacity: number;
  occupied: number;
  reserved: number;
  available: number;
  unavailable: number;
  spaces_available_for_return: number;
  physical_occupancy_percent: number | null;
  effective_utilization_percent: number | null;
  capacity_warning: boolean;
  capacity_status: string;
};

export type Vehicle = {
  id: string;
  type: "BIKE" | "MOTORBIKE";
  hub_id: string;
  parking_space_id: string | null;
  battery_percent: number;
  battery_status: string;
  low_battery: boolean;
  status: "Available" | "Reserved" | "In Use" | "Charging" | "Maintenance";
};

export type ParkingSpace = {
  id: string;
  hub_id: string;
  kind: string;
  status: "Available" | "Reserved" | "Occupied" | "Unavailable";
  vehicle_id: string | null;
};

export type ParkingResponse = {
  hub_id: string;
  counts: Record<ParkingSpace["status"], number>;
  capacity: Pick<Hub,
    | "total_spaces"
    | "usable_capacity"
    | "occupied"
    | "reserved"
    | "available"
    | "unavailable"
    | "spaces_available_for_return"
    | "physical_occupancy_percent"
    | "effective_utilization_percent"
    | "capacity_warning"
    | "capacity_status"
  >;
  spaces: ParkingSpace[];
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const message = body?.detail ?? `Request failed (${response.status})`;
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export const mobilityApi = {
  hubs: () => request<Hub[]>("/api/v1/mobility/hubs?sort_by_utilization=true"),
  hub: (id: string) => request<Hub>(`/api/v1/mobility/hubs/${id}`),
  vehicles: (id: string, availableOnly = false) =>
    request<Vehicle[]>(`/api/v1/mobility/hubs/${id}/vehicles?available_only=${availableOnly}`),
  parking: (id: string) => request<ParkingResponse>(`/api/v1/mobility/hubs/${id}/parking-spaces`),
  setVehicleStatus: (id: string, status: string, note: string) =>
    request(`/api/v1/mobility/vehicles/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, note }),
    }),
  setSpaceStatus: (id: string, status: string, note: string) =>
    request(`/api/v1/mobility/parking-spaces/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, note }),
    }),
};
