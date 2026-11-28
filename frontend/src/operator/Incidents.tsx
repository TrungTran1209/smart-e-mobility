/** P4: explicit lifecycle; closing an incident does not repair its resource. */
import { useState } from "react";
import { api, formatTime, query } from "../shared/api";
import type { Incident, User } from "../shared/api";
import type { PageProps } from "../shared/view";
import { useResource } from "../shared/hooks";
import {
  Button,
  Empty,
  ErrorState,
  Field,
  Icon,
  Loading,
  Modal,
  Notice,
  PageTitle,
  Panel,
  Status,
} from "../shared/ui";

export default function Incidents(props: PageProps) {
  const { hubs, revision, busy, run } = props;
  const [status, setStatus] = useState("");
  const [hubId, setHubId] = useState("");
  const [severity, setSeverity] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [type, setType] = useState("OTHER");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [resourceType, setResourceType] = useState("");
  const [resourceId, setResourceId] = useState("");
  const [newHub, setNewHub] = useState("");
  const [newSeverity, setNewSeverity] = useState("MEDIUM");
  const [note, setNote] = useState("");
  const [ownerId, setOwnerId] = useState("");
  const list = useResource<Incident[]>(
    `/operations/incidents${query({ status, hub_id: hubId, severity })}`,
    revision,
  );
  const detail = useResource<Incident>(
    selected ? `/operations/incidents/${selected}` : null,
    revision,
  );
  const staff = useResource<User[]>("/operations/users");
  const act = async (action: string) => {
    const result = await run(
      () =>
        api(`/operations/incidents/${selected}/actions`, "POST", {
          action,
          owner_id: action === "assign" ? ownerId : undefined,
          note: ["add_note", "resolve"].includes(action) ? note : undefined,
          resolution_summary: action === "resolve" ? note : undefined,
        }),
      "Đã cập nhật sự cố.",
    );
    if (result) setNote("");
  };
  const next: Record<string, [string, string]> = {
    NEW: ["acknowledge", "Tiếp nhận sự cố"],
    ACKNOWLEDGED: ["start_investigation", "Bắt đầu xử lý"],
    INVESTIGATING: ["resolve", "Xác nhận đã xử lý"],
    RESOLVED: ["close", "Đóng sự cố"],
  };
  return (
    <>
      <PageTitle
        eyebrow="THEO DÕI VÀ XỬ LÝ"
        title="Sự cố vận hành"
        description="Ghi nhận, phân công và xử lý sự cố theo từng bước, có lịch sử đầy đủ."
      >
        <Button onClick={() => setOpen(true)}>
          <Icon name="alert" />
          Ghi nhận sự cố
        </Button>
      </PageTitle>
      <Panel>
        <div className="form-grid">
          <Field label="Hub">
            <select value={hubId} onChange={(e) => setHubId(e.target.value)}>
              <option value="">Tất cả Hub</option>
              {hubs.map((h) => (
                <option value={h.id} key={h.id}>
                  {h.name}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Trạng thái">
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">Tất cả trạng thái</option>
              {["NEW", "ACKNOWLEDGED", "INVESTIGATING", "RESOLVED", "CLOSED"].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </Field>
          <Field label="Mức độ">
            <select value={severity} onChange={(e) => setSeverity(e.target.value)}>
              <option value="">Tất cả mức độ</option>
              {["LOW", "MEDIUM", "HIGH", "CRITICAL"].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </Field>
        </div>
      </Panel>
      <Panel title="Danh sách sự cố">
        {list.loading ? (
          <Loading />
        ) : list.error ? (
          <ErrorState error={list.error} retry={list.reload} />
        ) : list.data?.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Sự cố</th>
                  <th>Hub</th>
                  <th>Mức độ</th>
                  <th>Trạng thái</th>
                  <th>Lần ghi nhận</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {[...list.data]
                  .sort((a, b) => b.last_seen_at.localeCompare(a.last_seen_at))
                  .map((i) => (
                    <tr key={i.id}>
                      <td>
                        <strong>{i.title}</strong>
                        <p className="small muted">{formatTime(i.first_seen_at)}</p>
                      </td>
                      <td>{hubs.find((h) => h.id === i.hub_id)?.name ?? "Toàn mạng"}</td>
                      <td>
                        <Status value={i.severity} />
                      </td>
                      <td>
                        <Status value={i.status} />
                      </td>
                      <td>{i.occurrence_count}</td>
                      <td>
                        <Button
                          variant="secondary"
                          onClick={() => {
                            setSelected(i.id);
                            setNote("");
                          }}
                        >
                          Xử lý
                        </Button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty
            title="Chưa có sự cố phù hợp"
            description="Sự cố có thể được ghi nhận thủ công hoặc tự động từ hoạt động của tài nguyên."
          />
        )}
      </Panel>
      {selected && (
        <Modal wide title="Hồ sơ sự cố" close={() => setSelected(null)}>
          {detail.loading ? (
            <Loading />
          ) : detail.error ? (
            <ErrorState error={detail.error} retry={detail.reload} />
          ) : (
            detail.data && (
              <div className="stack">
                <div className="record-row">
                  <h3>{detail.data.title}</h3>
                  <div className="inline">
                    <Status value={detail.data.severity} />
                    <Status value={detail.data.status} />
                  </div>
                </div>
                <p>{detail.data.description}</p>
                <dl className="detail-list">
                  <dt>Người phụ trách</dt>
                  <dd>
                    {staff.data?.find((u) => u.id === detail.data?.owner_id)?.name ??
                      "Chưa phân công"}
                  </dd>
                  <dt>Số lần ghi nhận</dt>
                  <dd>{detail.data.occurrence_count}</dd>
                  <dt>Tóm tắt xử lý</dt>
                  <dd>{detail.data.resolution_summary ?? "—"}</dd>
                </dl>
                <ol className="timeline">
                  {detail.data.timeline.map((event, i) => (
                    <li key={i}>
                      <i />
                      <div>
                        <strong>{event.action}</strong>
                        <p>{event.note}</p>
                        <span className="small muted">
                          {formatTime(event.at)} · {event.actor_id}
                        </span>
                      </div>
                    </li>
                  ))}
                </ol>
                {detail.data.status !== "CLOSED" && (
                  <>
                    <div className="inline-form">
                      <Field label="Phân công">
                        <select value={ownerId} onChange={(e) => setOwnerId(e.target.value)}>
                          <option value="">Chọn người xử lý</option>
                          {staff.data?.map((u) => (
                            <option key={u.id} value={u.id}>
                              {u.name} · {u.role}
                            </option>
                          ))}
                        </select>
                      </Field>
                      <Button
                        variant="secondary"
                        disabled={busy || !ownerId}
                        onClick={() => act("assign")}
                      >
                        Phân công
                      </Button>
                    </div>
                    <Field
                      label={
                        detail.data.status === "INVESTIGATING"
                          ? "Tóm tắt xử lý (bắt buộc khi xác nhận)"
                          : "Ghi chú bổ sung"
                      }
                    >
                      <textarea value={note} onChange={(e) => setNote(e.target.value)} />
                    </Field>
                    <div className="actions">
                      <Button
                        variant="secondary"
                        disabled={busy || !note.trim()}
                        onClick={() => act("add_note")}
                      >
                        Thêm ghi chú
                      </Button>
                      {next[detail.data.status] && (
                        <Button
                          disabled={
                            busy || (detail.data.status === "INVESTIGATING" && !note.trim())
                          }
                          onClick={() => act(next[detail.data!.status][0])}
                        >
                          {next[detail.data.status][1]}
                          <Icon name="arrow" size={16} />
                        </Button>
                      )}
                    </div>
                  </>
                )}
                <Notice>
                  Đóng sự cố ghi nhận việc xử lý. Cổng sạc hoặc xe cần được khôi phục riêng tại màn
                  hình tài nguyên.
                </Notice>
              </div>
            )
          )}
        </Modal>
      )}
      {open && (
        <Modal title="Ghi nhận sự cố" close={() => setOpen(false)}>
          <form
            className="stack"
            onSubmit={async (e) => {
              e.preventDefault();
              const result = await run(
                () =>
                  api<Incident>("/operations/incidents", "POST", {
                    type,
                    severity: newSeverity,
                    title,
                    description,
                    hub_id: newHub || undefined,
                    resource_type: resourceType || undefined,
                    resource_id: resourceType ? resourceId || undefined : undefined,
                  }),
                "Đã ghi nhận sự cố.",
              );
              if (result) {
                setOpen(false);
                setSelected(result.id);
                setTitle("");
                setDescription("");
              }
            }}
          >
            <Field label="Tiêu đề">
              <input
                required
                maxLength={160}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </Field>
            <div className="form-grid">
              <Field label="Loại">
                <select value={type} onChange={(e) => setType(e.target.value)}>
                  {[
                    "OTHER",
                    "VEHICLE_FAILURE",
                    "CHARGER_FAILURE",
                    "HUB_OVER_CAPACITY",
                    "VEHICLE_SHORTAGE",
                  ].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </Field>
              <Field label="Mức độ">
                <select value={newSeverity} onChange={(e) => setNewSeverity(e.target.value)}>
                  {["LOW", "MEDIUM", "HIGH", "CRITICAL"].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </Field>
            </div>
            <Field label="Hub liên quan">
              <select value={newHub} onChange={(e) => setNewHub(e.target.value)}>
                <option value="">Toàn mạng / chưa xác định</option>
                {hubs.map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.name}
                  </option>
                ))}
              </select>
            </Field>
            <div className="form-grid">
              <Field label="Tài nguyên cụ thể">
                <select value={resourceType} onChange={(e) => setResourceType(e.target.value)}>
                  <option value="">Không gắn tài nguyên</option>
                  <option value="Vehicle">Xe</option>
                  <option value="Point">Cổng sạc</option>
                  <option value="Space">Chỗ đỗ</option>
                  <option value="Hub">Hub</option>
                </select>
              </Field>
              {resourceType && (
                <Field label="Mã tài nguyên">
                  <input
                    required
                    value={resourceId}
                    onChange={(e) => setResourceId(e.target.value)}
                    placeholder="Ví dụ: EV-001"
                  />
                </Field>
              )}
            </div>
            <Field label="Mô tả">
              <textarea
                required
                maxLength={2000}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </Field>
            <p className="small muted">
              Sự cố cùng loại và cùng tài nguyên chưa đóng được gộp vào một hồ sơ.
            </p>
            <div className="modal-actions">
              <Button disabled={busy} type="submit">
                Ghi nhận
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
