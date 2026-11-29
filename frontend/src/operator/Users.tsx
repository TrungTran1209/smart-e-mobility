/** Read-only user lookup for Operator/Supervisor incident and fleet support. */
import { useMemo, useState } from "react";
import { formatTime } from "../shared/api";
import type { Booking, ChargeRequest, ParkingBooking, Rental, Role } from "../shared/api";
import type { PageProps } from "../shared/view";
import { useResource } from "../shared/hooks";
import {
  Button,
  Empty,
  ErrorState,
  Icon,
  Kpi,
  Loading,
  Modal,
  PageTitle,
  Panel,
  Status,
  label,
} from "../shared/ui";

interface DirectoryUser {
  id: string;
  name: string;
  email: string;
  student_number: string;
  role: Role;
  active: boolean;
  active_booking: Booking | null;
  active_rental: Rental | null;
  active_parking: ParkingBooking | null;
  active_charging: ChargeRequest | null;
  total_rentals: number;
}

const ROLE_LABELS: Record<Role, string> = {
  STUDENT: "Sinh viên",
  OPERATOR: "Điều phối viên",
  SUPERVISOR: "Giám sát viên",
};

export default function Users(props: PageProps) {
  const { hubs, revision, refresh } = props;
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState<"ALL" | Role>("ALL");
  const [selected, setSelected] = useState<DirectoryUser | null>(null);

  const directory = useResource<DirectoryUser[]>("/operations/user-directory", revision);

  const filtered = useMemo(() => {
    const list = directory.data ?? [];
    const q = search.trim().toLowerCase();
    return list.filter((u) => {
      if (roleFilter !== "ALL" && u.role !== roleFilter) return false;
      if (!q) return true;
      return `${u.id} ${u.name} ${u.email} ${u.student_number}`.toLowerCase().includes(q);
    });
  }, [directory.data, search, roleFilter]);

  const hubName = (hubId: string | null | undefined) =>
    hubId ? (hubs.find((h) => h.id === hubId)?.name ?? hubId) : "—";

  if (directory.loading) return <Loading />;
  if (directory.error) return <ErrorState error={directory.error} retry={directory.reload} />;

  const all = directory.data ?? [];
  const students = all.filter((u) => u.role === "STUDENT");
  const activeTrips = all.filter((u) => u.active_rental || u.active_booking).length;
  const activeCharges = all.filter((u) => u.active_charging || u.active_parking).length;

  return (
    <>
      <PageTitle
        title="Tra cứu người dùng"
        description="Xem thông tin tài khoản và hoạt động hiện tại (đặt xe, chuyến đi, đỗ/sạc) để hỗ trợ vận hành."
      >
        <Button variant="secondary" onClick={refresh}>
          <Icon name="refresh" size={16} />
          Làm mới
        </Button>
      </PageTitle>

      <div className="kpi-grid three">
        <Kpi title="Tổng tài khoản" value={all.length} detail={`${students.length} sinh viên`} icon="shield" />
        <Kpi title="Đang giữ / đi xe" value={activeTrips} icon="bike" />
        <Kpi title="Đang đỗ / sạc" value={activeCharges} icon="bolt" />
      </div>

      <Panel title="Danh sách người dùng">
        <div className="filter-toolbar">
          <div className="search-input">
            <Icon name="search" size={16} />
            <input
              aria-label="Tìm người dùng"
              placeholder="Tìm tên, email, MSSV hoặc mã…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="inline wrap">
            {(
              [
                ["ALL", `Tất cả (${all.length})`],
                ["STUDENT", "Sinh viên"],
                ["OPERATOR", "Điều phối"],
                ["SUPERVISOR", "Giám sát"],
              ] as const
            ).map(([key, text]) => (
              <button
                key={key}
                type="button"
                className={`pill ${roleFilter === key ? "active" : ""}`}
                onClick={() => setRoleFilter(key)}
              >
                {text}
              </button>
            ))}
          </div>
        </div>

        {filtered.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Người dùng</th>
                  <th>Mã / MSSV</th>
                  <th>Vai trò</th>
                  <th>Hoạt động hiện tại</th>
                  <th>Số chuyến</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {filtered.map((u) => {
                  const hasActivity = Boolean(
                    u.active_booking || u.active_rental || u.active_parking || u.active_charging,
                  );
                  return (
                    <tr key={u.id}>
                      <td>
                        <strong>{u.name}</strong>
                        <p className="small muted">{u.email}</p>
                      </td>
                      <td className="mono">
                        {u.student_number}
                        <p className="small muted">{u.id}</p>
                      </td>
                      <td>
                        <span className={`badge ${u.role === "STUDENT" ? "neutral" : "good"}`}>
                          {ROLE_LABELS[u.role]}
                        </span>
                      </td>
                      <td>
                        {hasActivity ? (
                          <div className="inline wrap">
                            {u.active_rental && (
                              <span className="badge good">Đang đi {u.active_rental.vehicle_id}</span>
                            )}
                            {u.active_booking && (
                              <span className="badge warm">Giữ {u.active_booking.vehicle_id}</span>
                            )}
                            {u.active_charging && (
                              <span className="badge warm">
                                Sạc {u.active_charging.vehicle_id} ({label(u.active_charging.status)})
                              </span>
                            )}
                            {u.active_parking && (
                              <span className="badge neutral">
                                Đỗ {u.active_parking.parking_space_id}
                              </span>
                            )}
                          </div>
                        ) : (
                          <span className="muted small">Không có hoạt động</span>
                        )}
                      </td>
                      <td>{u.total_rentals}</td>
                      <td>
                        <Button variant="secondary" onClick={() => setSelected(u)}>
                          Chi tiết
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty title="Không tìm thấy người dùng phù hợp" />
        )}
      </Panel>

      {selected && (
        <Modal title={selected.name} close={() => setSelected(null)}>
          <div className="stack">
            <dl className="detail-list">
              <dt>Mã tài khoản</dt>
              <dd className="mono">{selected.id}</dd>
              <dt>Email</dt>
              <dd>{selected.email}</dd>
              <dt>{selected.role === "STUDENT" ? "MSSV" : "Mã nhân sự"}</dt>
              <dd className="mono">{selected.student_number}</dd>
              <dt>Vai trò</dt>
              <dd>{ROLE_LABELS[selected.role]}</dd>
              <dt>Trạng thái</dt>
              <dd>
                <Status value={selected.active ? "Available" : "Unavailable"} />
              </dd>
              <dt>Tổng chuyến đi</dt>
              <dd>{selected.total_rentals}</dd>
            </dl>

            {selected.active_rental && (
              <Panel title="Chuyến đi đang hoạt động">
                <dl className="detail-list">
                  <dt>Xe</dt>
                  <dd className="mono">{selected.active_rental.vehicle_id}</dd>
                  <dt>Xuất phát</dt>
                  <dd>{hubName(selected.active_rental.start_hub_id)}</dd>
                  <dt>Bắt đầu</dt>
                  <dd>{formatTime(selected.active_rental.started_at)}</dd>
                </dl>
              </Panel>
            )}

            {selected.active_booking && (
              <Panel title="Đơn giữ xe chờ nhận">
                <dl className="detail-list">
                  <dt>Xe</dt>
                  <dd className="mono">{selected.active_booking.vehicle_id}</dd>
                  <dt>Hub</dt>
                  <dd>{hubName(selected.active_booking.hub_id)}</dd>
                  <dt>Hạn nhận</dt>
                  <dd>{formatTime(selected.active_booking.pickup_deadline)}</dd>
                </dl>
              </Panel>
            )}

            {selected.active_charging && (
              <Panel title="Yêu cầu sạc hiện tại">
                <dl className="detail-list">
                  <dt>Xe</dt>
                  <dd className="mono">{selected.active_charging.vehicle_id}</dd>
                  <dt>Hub</dt>
                  <dd>{hubName(selected.active_charging.hub_id)}</dd>
                  <dt>Trạng thái</dt>
                  <dd>
                    <Status value={selected.active_charging.status} />
                  </dd>
                </dl>
              </Panel>
            )}
          </div>
        </Modal>
      )}
    </>
  );
}
