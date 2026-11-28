/** Recommendations are drafts; approval acquires live holds transactionally. */
import { useState } from "react";
import { api, formatTime } from "../shared/api";
import type { JsonRecord, Plan, Vehicle } from "../shared/api";
import type { PageProps } from "../shared/view";
import { useResource } from "../shared/hooks";
import {
  Battery,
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

export default function Plans(props: PageProps) {
  const { hubs, revision, run, busy, user } = props;
  const activeHubs = hubs.filter((h) => h.active);
  const [analysis, setAnalysis] = useState<JsonRecord | null>(null);
  const [editor, setEditor] = useState<{ id?: string; requested?: number } | null>(null);
  const [source, setSource] = useState(activeHubs[0]?.id ?? "");
  const [target, setTarget] = useState(activeHubs[1]?.id ?? "");
  const [ids, setIds] = useState<string[]>([]);
  const [detailId, setDetailId] = useState<string | null>(null);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const list = useResource<Plan[]>("/operations/redistribution-plans", revision);
  const detail = useResource<Plan>(
    detailId ? `/operations/redistribution-plans/${detailId}` : null,
    revision,
  );
  const vehicles = useResource<Vehicle[]>(
    editor ? `/mobility/hubs/${source}/vehicles` : null,
    revision,
  );
  const action = (id: string, name: string) =>
    run(
      () => api(`/operations/redistribution-plans/${id}/actions`, "POST", { action: name }),
      "Đã cập nhật kế hoạch điều chuyển.",
    );
  const openEditor = (plan?: Plan) => {
    setSource(plan?.source_hub_id ?? activeHubs[0]?.id ?? "");
    setTarget(plan?.target_hub_id ?? activeHubs[1]?.id ?? "");
    setIds(plan?.vehicle_ids ?? []);
    setEditor(plan ? { id: plan.id, requested: plan.requested_quantity } : {});
  };
  return (
    <>
      <PageTitle
        eyebrow="CÂN BẰNG TÀI NGUYÊN"
        title="Điều chuyển xe"
        description="Đề xuất, duyệt, xuất phát và xác nhận từng xe đến nơi."
      >
        <Button
          variant="secondary"
          disabled={busy}
          onClick={async () => {
            const value = await run(() =>
              api<JsonRecord>("/operations/redistribution/recommendations", "POST", {
                horizon_minutes: 60,
              }),
            );
            if (value) setAnalysis(value);
          }}
        >
          <Icon name="chart" />
          Phân tích nhu cầu
        </Button>
        <Button onClick={() => openEditor()}>
          <Icon name="arrows" />
          Tạo kế hoạch
        </Button>
      </PageTitle>
      {analysis && (
        <Panel
          title="Gợi ý cho 60 phút tiếp theo"
          description="Theo profile nhu cầu demo; mỗi Hub nguồn giữ nhu cầu dự kiến và 1 xe an toàn."
        >
          {analysis.recommendations.length ? (
            analysis.recommendations.map((rec: JsonRecord, index: number) => (
              <div className="recommendation-row" key={index}>
                <div>
                  <strong>
                    {hubs.find((h) => h.id === rec.source_hub_id)?.name} →{" "}
                    {hubs.find((h) => h.id === rec.target_hub_id)?.name}
                  </strong>
                  <p className="small muted">{rec.rationale}</p>
                  <p className="small mono">{rec.vehicle_ids.join(", ")}</p>
                </div>
                <Button
                  variant="secondary"
                  disabled={busy}
                  onClick={() =>
                    run(
                      () =>
                        api("/operations/redistribution-plans", "POST", {
                          source_hub_id: rec.source_hub_id,
                          target_hub_id: rec.target_hub_id,
                          vehicle_ids: rec.vehicle_ids,
                        }),
                      "Đã tạo kế hoạch chờ duyệt.",
                    )
                  }
                >
                  Tạo đề xuất
                </Button>
              </div>
            ))
          ) : (
            <p className="muted">
              Chưa có cặp nguồn và đích đáp ứng toàn bộ điều kiện điều chuyển.
            </p>
          )}
          {Array.isArray(analysis.hub_gaps) && analysis.hub_gaps.length > 0 && (
            <div className="table-wrap" style={{ marginTop: 14 }}>
              <table>
                <thead>
                  <tr>
                    <th>Hub</th>
                    <th>Xe khả dụng</th>
                    <th>Nhu cầu dự kiến</th>
                    <th>Dư / Thiếu</th>
                    <th>Chỗ nhận</th>
                  </tr>
                </thead>
                <tbody>
                  {analysis.hub_gaps.map((g: JsonRecord) => (
                    <tr key={g.hub_id}>
                      <td>
                        <strong>{hubs.find((h) => h.id === g.hub_id)?.name ?? g.hub_id}</strong>
                      </td>
                      <td>{g.eligible_count}</td>
                      <td>{g.forecast_demand}</td>
                      <td>
                        {g.surplus > 0 ? (
                          <span className="badge good">Dư {g.surplus}</span>
                        ) : g.shortage > 0 ? (
                          <span className="badge warm">Thiếu {g.shortage}</span>
                        ) : (
                          <span className="muted">Cân bằng</span>
                        )}
                      </td>
                      <td>{g.return_slots}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      )}
      <Panel title="Các kế hoạch">
        {list.loading ? (
          <Loading />
        ) : list.error ? (
          <ErrorState error={list.error} retry={list.reload} />
        ) : list.data?.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Tuyến điều chuyển</th>
                  <th>Số xe</th>
                  <th>Nguồn đề xuất</th>
                  <th>Trạng thái</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {[...list.data]
                  .sort((a, b) => b.created_at.localeCompare(a.created_at))
                  .map((plan) => (
                    <tr key={plan.id}>
                      <td>
                        <strong>
                          {hubs.find((h) => h.id === plan.source_hub_id)?.name} →{" "}
                          {hubs.find((h) => h.id === plan.target_hub_id)?.name}
                        </strong>
                        <p className="small muted">{formatTime(plan.created_at)}</p>
                      </td>
                      <td>
                        {plan.vehicle_ids.length}/{plan.requested_quantity}
                      </td>
                      <td>{plan.simulation_origin ? "What-if" : "Vận hành"}</td>
                      <td>
                        <Status value={plan.status} />
                      </td>
                      <td>
                        <Button variant="secondary" onClick={() => setDetailId(plan.id)}>
                          Xem & xử lý
                        </Button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty
            title="Chưa có kế hoạch điều chuyển"
            description="Phân tích nhu cầu hoặc tạo bản nháp từ phương án B trong What-if."
          />
        )}
      </Panel>
      {detailId && (
        <Modal wide title="Chi tiết kế hoạch" close={() => setDetailId(null)}>
          {detail.loading ? (
            <Loading />
          ) : detail.error ? (
            <ErrorState error={detail.error} retry={detail.reload} />
          ) : (
            detail.data && (
              <div className="stack">
                <div className="record-row">
                  <h3>
                    {hubs.find((h) => h.id === detail.data?.source_hub_id)?.name} →{" "}
                    {hubs.find((h) => h.id === detail.data?.target_hub_id)?.name}
                  </h3>
                  <Status value={detail.data.status} />
                </div>
                <p>
                  {detail.data.requested_quantity} xe yêu cầu · {detail.data.vehicle_ids.length} xe
                  được chọn
                </p>
                <div className="chips">
                  {detail.data.vehicle_ids.map((id) => (
                    <span className="chip" key={id}>
                      {id}
                    </span>
                  ))}
                </div>
                {detail.data.simulation_origin && (
                  <Notice>
                    Phương án từ What-if cần được kiểm tra lại theo dữ liệu hiện tại. Bản nháp chưa
                    giữ xe hoặc chỗ đỗ.
                  </Notice>
                )}
                <div className="actions">
                  {["DRAFT", "PROPOSED"].includes(detail.data.status) && (
                    <>
                      <Button variant="secondary" onClick={() => openEditor(detail.data!)}>
                        Sửa xe / tuyến
                      </Button>
                      {user.role === "SUPERVISOR" ? (
                        <>
                          <Button disabled={busy} onClick={() => action(detailId, "approve")}>
                            Duyệt & giữ tài nguyên
                          </Button>
                          <Button
                            variant="ghost"
                            disabled={busy}
                            onClick={() => action(detailId, "reject")}
                          >
                            Từ chối
                          </Button>
                        </>
                      ) : (
                        <span className="muted small">Chờ Supervisor duyệt</span>
                      )}
                    </>
                  )}
                  {detail.data.status === "APPROVED" && (
                    <Button disabled={busy} onClick={() => action(detailId, "dispatch")}>
                      Xác nhận xuất phát
                    </Button>
                  )}
                  {["DRAFT", "PROPOSED", "APPROVED"].includes(detail.data.status) && (
                    <Button
                      variant="ghost"
                      disabled={busy}
                      onClick={() => action(detailId, "cancel")}
                    >
                      Hủy kế hoạch
                    </Button>
                  )}
                </div>
                {!!detail.data.items.length && (
                  <>
                    <h3>Nhiệm vụ từng xe</h3>
                    {detail.data.items.map((item) => (
                      <div className="transfer-item" key={item.id}>
                        <div className="record-row">
                          <div>
                            <strong>{item.vehicle_id}</strong>
                            <p className="small muted">Đích: {item.target_parking_space_id}</p>
                          </div>
                          <Status value={item.status} />
                        </div>
                        {detail.data!.status === "IN_PROGRESS" && item.status !== "ARRIVED" && (
                          <>
                            <input
                              aria-label={`Ghi chú cho ${item.vehicle_id}`}
                              placeholder="Ghi chú nhiệm vụ"
                              value={notes[item.id] ?? item.note ?? ""}
                              onChange={(e) =>
                                setNotes((n) => ({ ...n, [item.id]: e.target.value }))
                              }
                            />
                            <div className="actions">
                              {["DISPATCHED", "BLOCKED"].map((s) => (
                                <Button
                                  key={s}
                                  variant="secondary"
                                  disabled={busy || item.status === s}
                                  onClick={() =>
                                    run(
                                      () =>
                                        api(
                                          `/operations/redistribution-plans/${detailId}/items/${item.id}`,
                                          "PATCH",
                                          { status: s, note: notes[item.id] ?? item.note },
                                        ),
                                      "Đã cập nhật nhiệm vụ.",
                                    )
                                  }
                                >
                                  {s === "BLOCKED" ? "Báo vướng" : "Tiếp tục di chuyển"}
                                </Button>
                              ))}
                              <Button
                                disabled={busy}
                                onClick={() =>
                                  run(
                                    () =>
                                      api(
                                        `/operations/redistribution-plans/${detailId}/items/${item.id}`,
                                        "PATCH",
                                        { status: "ARRIVED", note: notes[item.id] ?? item.note },
                                      ),
                                    "Đã xác nhận xe và chỗ đỗ tại Hub đích.",
                                  )
                                }
                              >
                                Xác nhận đến nơi
                              </Button>
                            </div>
                          </>
                        )}
                      </div>
                    ))}
                  </>
                )}
              </div>
            )
          )}
        </Modal>
      )}
      {editor && (
        <Modal
          title={editor.id ? "Sửa kế hoạch trước khi duyệt" : "Tạo kế hoạch điều chuyển"}
          close={() => setEditor(null)}
        >
          <form
            className="stack"
            onSubmit={async (e) => {
              e.preventDefault();
              const result = await run(
                () =>
                  api(
                    `/operations/redistribution-plans${editor.id ? `/${editor.id}` : ""}`,
                    editor.id ? "PATCH" : "POST",
                    { source_hub_id: source, target_hub_id: target, vehicle_ids: ids },
                  ),
                "Đã lưu kế hoạch.",
              );
              if (result) setEditor(null);
            }}
          >
            <div className="form-grid">
              <Field label="Hub nguồn">
                <select
                  value={source}
                  onChange={(e) => {
                    setSource(e.target.value);
                    setIds([]);
                  }}
                >
                  {activeHubs.map((h) => (
                    <option value={h.id} key={h.id}>
                      {h.name}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Hub đích">
                <select value={target} onChange={(e) => setTarget(e.target.value)}>
                  {activeHubs
                    .filter((h) => h.id !== source)
                    .map((h) => (
                      <option value={h.id} key={h.id}>
                        {h.name}
                      </option>
                    ))}
                </select>
              </Field>
            </div>
            <Notice>
              Nguồn cần giữ nhu cầu 60 phút và 1 xe dự trữ. Xe có lịch trùng, đang sạc hoặc đã được
              giữ cho kế hoạch khác không thể chọn.
            </Notice>
            {editor.requested && (
              <p className="small">
                Số lượng ban đầu: {editor.requested}; lưu sửa sẽ dùng số xe bạn chọn.
              </p>
            )}
            {vehicles.loading ? (
              <Loading />
            ) : vehicles.error ? (
              <ErrorState error={vehicles.error} retry={vehicles.reload} />
            ) : (
              <div className="vehicle-checklist">
                {vehicles.data?.map((v) => (
                  <label className={`vehicle-check ${!v.rentable ? "disabled" : ""}`} key={v.id}>
                    <input
                      type="checkbox"
                      disabled={!v.rentable}
                      checked={ids.includes(v.id)}
                      onChange={(e) =>
                        setIds((current) =>
                          e.target.checked
                            ? [...current, v.id]
                            : current.filter((id) => id !== v.id),
                        )
                      }
                    />
                    <strong>{v.id}</strong>
                    <Battery value={v.battery_percent} />
                    <Status value={v.status} />
                  </label>
                ))}
              </div>
            )}
            <div className="modal-actions">
              <Button type="submit" disabled={busy || !ids.length || source === target}>
                Lưu {ids.length} xe
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
