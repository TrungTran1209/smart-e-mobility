import { useCallback, useEffect, useState } from "react";
import {
  getCurrentActor,
  operationsApi,
  RedistributionCandidate,
  RedistributionPlanDTO,
  RedistributionRecommendationResponse,
  TransferItemDTO,
  TransferItemStatusType,
} from "../src/api";
import { ConfirmDialog, formatDateTime, StatusBadge } from "../shared/P4Primitives";
import {
  IconAlertTriangle,
  IconCheck,
  IconClock,
  IconRefresh,
  IconTruck,
  IconX,
} from "../shared/Icons";

type Props = {
  initialPlanId?: string | null;
  onClearInitialPlan?: () => void;
};

const ACTIVE_HUBS = ["HUB_METRO", "HUB_LIBRARY", "HUB_DORM_A", "HUB_CAMPUS_EAST"];

export function RedistributionView({ initialPlanId, onClearInitialPlan }: Props) {
  const [subTab, setSubTab] = useState<"recommendations" | "plans">(
    initialPlanId ? "plans" : "recommendations",
  );

  // UC-P4-03 Recommendation State
  const [horizon, setHorizon] = useState(60);
  const [reserveOverride, setReserveOverride] = useState<string>("");
  const [dispatchCapOverride, setDispatchCapOverride] = useState<string>("");
  const [recData, setRecData] = useState<RedistributionRecommendationResponse | null>(null);
  const [recLoading, setRecLoading] = useState(false);

  // UC-P4-04 Plan State
  const [plans, setPlans] = useState<RedistributionPlanDTO[]>([]);
  const [planStatusFilter, setPlanStatusFilter] = useState("ALL");
  const [selectedPlanId, setSelectedPlanId] = useState<string | null>(initialPlanId ?? null);
  const [selectedPlan, setSelectedPlan] = useState<RedistributionPlanDTO | null>(null);
  const [plansLoading, setPlansLoading] = useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  // Edit Plan Modal
  const [editOpen, setEditOpen] = useState(false);
  const [editName, setEditName] = useState("");
  const [editSource, setEditSource] = useState("");
  const [editTarget, setEditTarget] = useState("");
  const [editQty, setEditQty] = useState(1);
  const [editReason, setEditReason] = useState("");

  // Create Manual Plan Modal
  const [manualOpen, setManualOpen] = useState(false);
  const [manualName, setManualName] = useState("Điều chuyển cân bằng đội xe ca chiều");
  const [manualSource, setManualSource] = useState("HUB_CAMPUS_EAST");
  const [manualTarget, setManualTarget] = useState("HUB_METRO");
  const [manualQty, setManualQty] = useState(1);
  const [manualReason, setManualReason] = useState("Bổ sung xe cho Hub Metro giờ cao điểm");

  // Plan Lifecycle Confirm Dialog
  const [planActionModal, setPlanActionModal] = useState<
    null | "submit" | "approve" | "request_changes" | "reject" | "dispatch" | "complete" | "cancel"
  >(null);
  const [actionReason, setActionReason] = useState("");
  const [dispatchLead, setDispatchLead] = useState("Đội Điều vận Ca A (Lê Văn Tùng)");

  const runAnalysis = useCallback(async () => {
    setRecLoading(true);
    setError("");
    try {
      const res = await operationsApi.generateRedistribution({
        horizon_minutes: horizon,
        safety_reserve_override:
          reserveOverride.trim() !== "" ? Number(reserveOverride) : null,
        dispatch_capacity_override:
          dispatchCapOverride.trim() !== "" ? Number(dispatchCapOverride) : null,
      });
      setRecData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể sinh khuyến nghị điều phối.");
    } finally {
      setRecLoading(false);
    }
  }, [horizon, reserveOverride, dispatchCapOverride]);

  const loadPlans = useCallback(async () => {
    setPlansLoading(true);
    setError("");
    try {
      const list = await operationsApi.listPlans(planStatusFilter);
      setPlans(list);
      setSelectedPlanId((prev) => {
        if (initialPlanId) return initialPlanId;
        if (prev && list.some((p) => p.plan_id === prev)) return prev;
        return list[0]?.plan_id ?? null;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải danh sách kế hoạch.");
    } finally {
      setPlansLoading(false);
    }
  }, [planStatusFilter, initialPlanId]);

  const loadPlanDetail = useCallback(async (planId: string) => {
    try {
      const p = await operationsApi.getPlan(planId);
      setSelectedPlan(p);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải chi tiết kế hoạch.");
    }
  }, []);

  useEffect(() => {
    void runAnalysis();
    void loadPlans();
  }, [runAnalysis, loadPlans]);

  useEffect(() => {
    if (initialPlanId) {
      setSubTab("plans");
      setPlanStatusFilter("ALL");
      setSelectedPlanId(initialPlanId);
      onClearInitialPlan?.();
    }
  }, [initialPlanId, onClearInitialPlan]);

  useEffect(() => {
    if (selectedPlanId) {
      void loadPlanDetail(selectedPlanId);
    } else {
      setSelectedPlan(null);
    }
  }, [selectedPlanId, loadPlanDetail]);

  const createPlanFromCandidate = async (
    cand: RedistributionCandidate,
    submitImmediately: boolean,
  ) => {
    setBusy(true);
    setError("");
    try {
      const plan = await operationsApi.createPlan({
        name: `Điều chuyển ${cand.recommended_quantity} xe: ${cand.source_hub_name} → ${cand.target_hub_name}`,
        source_hub_id: cand.source_hub_id,
        target_hub_id: cand.target_hub_id,
        quantity: cand.recommended_quantity,
        vehicle_ids: cand.eligible_vehicles.map((v) => v.id),
        horizon_minutes: horizon,
        reason: cand.rationale,
        submit_immediately: submitImmediately,
        snapshot_id: recData?.snapshot.snapshot_id,
      });
      setToast(
        `Đã tạo kế hoạch ${plan.plan_id} ở trạng thái ${plan.status}.`,
      );
      setPlanStatusFilter("ALL");
      await loadPlans();
      setSelectedPlanId(plan.plan_id);
      setSelectedPlan(plan);
      setSubTab("plans");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tạo kế hoạch từ đề xuất.");
    } finally {
      setBusy(false);
    }
  };

  const handleCreateManualPlan = async () => {
    setBusy(true);
    setError("");
    try {
      const plan = await operationsApi.createPlan({
        name: manualName.trim(),
        source_hub_id: manualSource,
        target_hub_id: manualTarget,
        quantity: manualQty,
        horizon_minutes: horizon,
        reason: manualReason.trim(),
        submit_immediately: false,
      });
      setManualOpen(false);
      setToast(`Đã tạo bản nháp kế hoạch ${plan.plan_id}.`);
      setPlanStatusFilter("ALL");
      await loadPlans();
      setSelectedPlanId(plan.plan_id);
      setSelectedPlan(plan);
      setSubTab("plans");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tạo kế hoạch thủ công.");
    } finally {
      setBusy(false);
    }
  };

  const openEditPlan = () => {
    if (!selectedPlan) return;
    setEditName(selectedPlan.name);
    setEditSource(selectedPlan.source_hub_id);
    setEditTarget(selectedPlan.target_hub_id);
    setEditQty(selectedPlan.recommended_quantity);
    setEditReason("Điều chỉnh số lượng / lộ trình sau khi rà soát thực tế");
    setEditOpen(true);
  };

  const handleSaveEditPlan = async () => {
    if (!selectedPlan) return;
    setBusy(true);
    setError("");
    try {
      const updated = await operationsApi.editPlan(selectedPlan.plan_id, {
        name: editName.trim(),
        source_hub_id: editSource,
        target_hub_id: editTarget,
        quantity: editQty,
        reason: editReason.trim(),
      });
      setSelectedPlan(updated);
      setEditOpen(false);
      setToast(
        `Đã cập nhật kế hoạch lên phiên bản v${updated.version} (trạng thái hiện tại: ${updated.status}).`,
      );
      await loadPlans();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể chỉnh sửa kế hoạch.");
    } finally {
      setBusy(false);
    }
  };

  const executePlanTransition = async () => {
    if (!selectedPlan || !planActionModal) return;
    setBusy(true);
    setError("");
    try {
      const updated = await operationsApi.transitionPlanStatus(selectedPlan.plan_id, {
        action: planActionModal,
        reason: actionReason.trim() || undefined,
        dispatch_lead: planActionModal === "dispatch" ? dispatchLead.trim() : undefined,
      });
      setSelectedPlan(updated);
      setPlanActionModal(null);
      setActionReason("");
      setToast(`Kế hoạch ${updated.plan_id} đã chuyển sang ${updated.status}.`);
      await loadPlans();
      await runAnalysis();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể chuyển trạng thái kế hoạch.");
    } finally {
      setBusy(false);
    }
  };

  const handleItemTransition = async (
    item: TransferItemDTO,
    targetStatus: TransferItemStatusType,
  ) => {
    if (!selectedPlan) return;
    let exceptionReason: string | undefined;
    if (targetStatus === "BLOCKED") {
      const input = window.prompt(
        "Nhập lý do gián đoạn điều chuyển (Blocked):",
        "Xe gặp sự cố lốp trên đường vận chuyển",
      );
      if (!input || !input.trim()) return;
      exceptionReason = input.trim();
    }
    setBusy(true);
    setError("");
    try {
      const updated = await operationsApi.updateTransferItem(selectedPlan.plan_id, item.item_id, {
        status: targetStatus,
        assigned_to: selectedPlan.dispatch_lead ?? getCurrentActor().actorName,
        note: `Cập nhật trạng thái TransferItem -> ${targetStatus}`,
        exception_reason: exceptionReason,
      });
      setSelectedPlan(updated);
      setToast(
        `Đã cập nhật xe ${item.vehicle_id} sang ${targetStatus} (P1 Sync: ${
          updated.items.find((i) => i.item_id === item.item_id)?.p1_sync_status ?? "—"
        }).`,
      );
      await loadPlans();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể cập nhật TransferItem.");
    } finally {
      setBusy(false);
    }
  };

  const actor = getCurrentActor();

  return (
    <div className="p4-stack">
      <div className="operator-title-row">
        <div>
          <div className="eyebrow">
            <span className="eyebrow-line" /> VEHICLE REDISTRIBUTION (UC-P4-03 & UC-P4-04)
          </div>
          <h1>
            Điều phối & <em>cân bằng đội xe.</em>
          </h1>
          <p>
            Phân tích mất cân bằng cung–cầu theo công thức chuẩn, phê duyệt kế hoạch điều chuyển và
            theo dõi từng phương tiện qua TransferItem mà không làm sai lệch trạng thái P1.
          </p>
        </div>
        <div className="tab-switch">
          <button
            className={subTab === "recommendations" ? "current" : ""}
            onClick={() => setSubTab("recommendations")}
          >
            1. Đề xuất điều phối (UC-P4-03)
          </button>
          <button
            className={subTab === "plans" ? "current" : ""}
            onClick={() => setSubTab("plans")}
          >
            2. Phê duyệt & Theo dõi ({plans.length})
          </button>
        </div>
      </div>

      {toast && (
        <div className="p4-banner good">
          <span>✓ {toast}</span>
          <button className="p4-link-btn" onClick={() => setToast("")}>
            Đóng
          </button>
        </div>
      )}

      {error && (
        <div className="p4-banner danger">
          <span>! {error}</span>
          <button className="p4-link-btn" onClick={() => setError("")}>
            Đóng
          </button>
        </div>
      )}

      {subTab === "recommendations" ? (
        <>
          {/* Controls & Formula Explanation */}
          <div className="content-panel p4-panel">
            <div className="p4-filter-bar" style={{ padding: 0, border: 0 }}>
              <div className="p4-filter-group">
                <label>HORIZON DỰ BÁO</label>
                <select value={horizon} onChange={(e) => setHorizon(Number(e.target.value))}>
                  <option value={30}>30 phút</option>
                  <option value={60}>60 phút (Chuẩn)</option>
                  <option value={90}>90 phút</option>
                  <option value={120}>120 phút</option>
                </select>
              </div>
              <div className="p4-filter-group">
                <label>SAFETY RESERVE OVERRIDE</label>
                <input
                  type="number"
                  min={0}
                  max={20}
                  placeholder="Mặc định theo Hub"
                  value={reserveOverride}
                  onChange={(e) => setReserveOverride(e.target.value)}
                />
              </div>
              <div className="p4-filter-group">
                <label>DISPATCH BATCH LIMIT</label>
                <input
                  type="number"
                  min={1}
                  max={20}
                  placeholder="Mặc định: 4 xe/chuyến"
                  value={dispatchCapOverride}
                  onChange={(e) => setDispatchCapOverride(e.target.value)}
                />
              </div>
              <button
                className="p4-primary-btn"
                onClick={() => void runAnalysis()}
                disabled={recLoading}
              >
                <IconRefresh size={14} className={recLoading ? "spin-icon" : ""} />
                {recLoading ? "Đang tính toán…" : "Phân tích mất cân bằng"}
              </button>
              <button className="outline-button" onClick={() => setManualOpen(true)}>
                + Tạo Kế hoạch tùy chỉnh
              </button>
            </div>

            <div className="p4-formula-strip">
              <code>TargetFleet = ForecastDemand + SafetyReserve</code>
              <code>Surplus = max(0, Available - TargetFleet)</code>
              <code>Shortage = max(0, TargetFleet - Available)</code>
              <code>TransferQty = min(SurplusSrc, ShortageTgt, DestCap, DispatchCap)</code>
            </div>

            {recData && (
              <div className="p4-snapshot-strip">
                <span>
                  Snapshot: <b className="p4-mono">{recData.snapshot.snapshot_id}</b>
                </span>
                <span>Chụp lúc: {formatDateTime(recData.snapshot.captured_at)}</span>
                <span>
                  SHA-256: <code className="p4-mono">{recData.snapshot.checksum.slice(0, 14)}…</code>
                </span>
                <StatusBadge
                  status={recData.snapshot_fresh_for_approval ? "FRESH" : "STALE"}
                />
              </div>
            )}

            {recData && recData.diagnostics.length > 0 && (
              <div className="p4-subbox" style={{ marginTop: "10px" }}>
                <strong>Ghi chú ràng buộc mạng lưới:</strong>
                <ul>
                  {recData.diagnostics.map((d, i) => (
                    <li key={i}>{d}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Hub Imbalance Table */}
          <section className="content-panel p4-panel">
            <div className="panel-heading">
              <div>
                <span className="section-kicker">SUPPLY–DEMAND IMBALANCE MATRIX</span>
                <h2>Bảng cân đối cung – cầu từng Hub</h2>
              </div>
              <span className="unit-label">CHỈ ĐẾM XE AVAILABLE &amp; PIN &gt; 25%</span>
            </div>
            <div className="table-scroll">
              <table className="data-table p4-table">
                <thead>
                  <tr>
                    <th>HUB</th>
                    <th>TRẠNG THÁI</th>
                    <th>AVAILABLE (&gt;25%)</th>
                    <th>FORECAST</th>
                    <th>SAFETY RESERVE</th>
                    <th>TARGET FLEET</th>
                    <th>SURPLUS (DƯ)</th>
                    <th>SHORTAGE (THIẾU)</th>
                    <th>RETURN SLOTS</th>
                    <th>BỊ LOẠI (PIN YẾU / BẬN)</th>
                  </tr>
                </thead>
                <tbody>
                  {(recData?.hub_imbalance_report ?? []).map((row) => (
                    <tr key={row.hub_id}>
                      <td>
                        <div className="vehicle-name">
                          <strong>{row.hub_name}</strong>
                          <small>
                            {row.hub_id} · {row.demand_source}
                          </small>
                        </div>
                      </td>
                      <td>
                        <StatusBadge status={row.active ? "ACTIVE" : "INACTIVE"} />
                      </td>
                      <td>
                        <strong>{row.available_vehicles}</strong> xe
                      </td>
                      <td>{row.forecast_demand}</td>
                      <td>{row.safety_reserve}</td>
                      <td>
                        <strong>{row.target_fleet}</strong>
                      </td>
                      <td>
                        {row.surplus > 0 ? (
                          <span className="p4-badge sev-low">+{row.surplus} dư</span>
                        ) : (
                          "0"
                        )}
                      </td>
                      <td>
                        {row.shortage > 0 ? (
                          <span className="p4-badge sev-high">-{row.shortage} thiếu</span>
                        ) : (
                          "0"
                        )}
                      </td>
                      <td>{row.destination_capacity} chỗ</td>
                      <td>
                        <small>
                          Pin ≤25%: {row.excluded_vehicle_counts["low_battery"] ?? 0} · Bận/Bảo trì:{" "}
                          {row.excluded_vehicle_counts["not_available"] ?? 0} · Đã gán Plan:{" "}
                          {row.excluded_vehicle_counts["already_allocated"] ?? 0}
                        </small>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* Ranked Recommendations */}
          <section className="content-panel p4-panel">
            <div className="panel-heading">
              <div>
                <span className="section-kicker">RECOMMENDED TRANSFERS</span>
                <h2>
                  Khuyến nghị điều chuyển khả thi ({recData?.recommendations.length ?? 0})
                </h2>
              </div>
            </div>

            {!recData?.recommendations.length ? (
              <div className="empty-state">
                <span>✓</span>
                <strong>Không có cặp điều chuyển cần thực hiện</strong>
                <small>
                  Các Hub đang cân bằng hoặc không có đồng thời Hub dư xe (&gt; TargetFleet) và Hub
                  thiếu xe còn chỗ nhận.
                </small>
              </div>
            ) : (
              <div className="p4-rec-grid">
                {recData.recommendations.map((cand) => (
                  <div key={cand.candidate_id} className="p4-rec-card">
                    <div className="p4-rec-head">
                      <div>
                        <span className="p4-mono">{cand.candidate_id}</span>
                        <h3>
                          {cand.source_hub_name} <span>→</span> {cand.target_hub_name}
                        </h3>
                      </div>
                      <div className="p4-qty-pill">{cand.recommended_quantity} xe</div>
                    </div>

                    <p className="p4-desc">{cand.rationale}</p>

                    <div className="p4-stat-kv-grid">
                      <div className="p4-kv-box">
                        <small>Thời gian điều chuyển</small>
                        <strong>~{cand.estimated_duration_minutes} phút</strong>
                        <span>Ước tính (Estimated)</span>
                      </div>
                      <div className="p4-kv-box">
                        <small>Giảm thiếu hụt dự kiến</small>
                        <strong>-{cand.expected_shortage_reduction} xe</strong>
                        <span>
                          Thiếu hụt: {cand.shortage_before} → {cand.shortage_after}
                        </span>
                      </div>
                      <div className="p4-kv-box">
                        <small>Mức sử dụng Hub đích</small>
                        <strong>
                          {cand.current_target_utilization_pct ?? 0}% →{" "}
                          {cand.projected_target_utilization_pct ?? 0}%
                        </strong>
                        <span>Sau khi tiếp nhận xe</span>
                      </div>
                      <div className="p4-kv-box">
                        <small>Xe được chọn (Available, &gt;25%)</small>
                        <div className="p4-chip-wrap">
                          {cand.eligible_vehicles.map((v) => (
                            <span key={v.id} className="p4-veh-chip">
                              {v.id} ({v.battery_percent}%)
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>

                    <div className="p4-checks-box">
                      <strong>Kiểm tra ràng buộc (Constraint Checks):</strong>
                      <div className="p4-checks-list">
                        {cand.constraint_checks.map((ck) => (
                          <div key={ck.code} className="p4-check-item">
                            <span className={ck.passed ? "pass" : "fail"}>
                              {ck.passed ? "✓ PASS" : "! WARN"}
                            </span>
                            <b>{ck.code}:</b> <span>{ck.detail}</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="p4-rec-actions">
                      <button
                        className="outline-button"
                        disabled={busy}
                        onClick={() => void createPlanFromCandidate(cand, false)}
                      >
                        Lưu Bản nháp (Draft)
                      </button>
                      <button
                        className="p4-primary-btn"
                        disabled={busy}
                        onClick={() => void createPlanFromCandidate(cand, true)}
                      >
                        Tạo &amp; Gửi phê duyệt (Proposed)
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      ) : (
        /* UC-P4-04: Plan Approval & Tracking */
        <div className="p4-master-detail">
          <section className="content-panel p4-panel">
            <div className="panel-heading">
              <div>
                <span className="section-kicker">REDISTRIBUTION PLANS</span>
                <h2>Kế hoạch ({plans.length})</h2>
              </div>
              <select
                className="hub-select"
                value={planStatusFilter}
                onChange={(e) => setPlanStatusFilter(e.target.value)}
              >
                <option value="ALL">Tất cả</option>
                <option value="DRAFT">DRAFT</option>
                <option value="PROPOSED">PROPOSED</option>
                <option value="APPROVED">APPROVED</option>
                <option value="IN_PROGRESS">IN_PROGRESS</option>
                <option value="COMPLETED">COMPLETED</option>
                <option value="CANCELLED">CANCELLED</option>
              </select>
            </div>

            {plansLoading ? (
              <div className="loading-state">
                <span className="spinner" /> Đang tải kế hoạch…
              </div>
            ) : !plans.length ? (
              <div className="empty-state">
                <span>⇄</span>
                <strong>Chưa có kế hoạch điều phối</strong>
                <small>Hãy tạo bản nháp từ tab Đề xuất điều phối hoặc từ kết quả What-if Simulation.</small>
              </div>
            ) : (
              <div className="p4-list-cards">
                {plans.map((p) => (
                  <button
                    key={p.plan_id}
                    className={`p4-list-card ${selectedPlanId === p.plan_id ? "selected" : ""}`}
                    onClick={() => setSelectedPlanId(p.plan_id)}
                  >
                    <div className="p4-list-card-top">
                      <span className="p4-mono">
                        {p.plan_id} · v{p.version}
                      </span>
                      <StatusBadge status={p.status} />
                    </div>
                    <strong>{p.name}</strong>
                    <div className="p4-list-card-meta">
                      <span>
                        {p.source_hub_id} → {p.target_hub_id} ({p.recommended_quantity} xe)
                      </span>
                      {p.sync_status === "PENDING" && (
                        <span className="p4-occ-pill">P1 Sync: PENDING</span>
                      )}
                      {p.source_run_id && <span className="p4-occ-pill">Từ Simulation</span>}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </section>

          <section className="content-panel p4-panel">
            {!selectedPlan ? (
              <div className="empty-state">
                <span>⇄</span>
                <strong>Chọn một Kế hoạch để duyệt hoặc theo dõi điều chuyển</strong>
              </div>
            ) : (
              <div className="p4-stack">
                <div className="p4-detail-header">
                  <div>
                    <div className="p4-inline-badges">
                      <span className="p4-mono">
                        {selectedPlan.plan_id} (Phiên bản v{selectedPlan.version})
                      </span>
                      <StatusBadge status={selectedPlan.status} />
                      {selectedPlan.sync_status !== "NOT_APPLICABLE" && (
                        <span className="p4-occ-pill">
                          P1 Sync: {selectedPlan.sync_status}
                        </span>
                      )}
                      {selectedPlan.source_run_id && (
                        <span className="p4-occ-pill">
                          Nguồn What-if: {selectedPlan.source_run_id}
                        </span>
                      )}
                    </div>
                    <h2 style={{ marginTop: "8px" }}>{selectedPlan.name}</h2>
                    <p className="p4-desc">{selectedPlan.rationale}</p>
                  </div>
                </div>

                {/* Plan Lifecycle Stepper */}
                <div className="p4-stepper">
                  {(
                    ["DRAFT", "PROPOSED", "APPROVED", "IN_PROGRESS", "COMPLETED"] as const
                  ).map((st) => (
                    <div
                      key={st}
                      className={`p4-step ${selectedPlan.status === st ? "current" : ""}`}
                    >
                      <span>{st}</span>
                    </div>
                  ))}
                  {selectedPlan.status === "CANCELLED" && (
                    <div className="p4-step current">
                      <span>CANCELLED</span>
                    </div>
                  )}
                </div>

                {/* Critical P1 Sync Banner (Integration Gap A-02 / BR-OPS-11) */}
                {selectedPlan.sync_status === "PENDING" && (
                  <div className="p4-banner warn">
                    <div>
                      <strong>
                        Đồng bộ P1 đang chờ xác nhận (P1 Sync = PENDING · Integration Gap A-02):
                      </strong>
                      <p style={{ margin: "4px 0 0" }}>
                        Tất cả phương tiện đã được xác nhận <b>ARRIVED</b> trên{" "}
                        <code>TransferItem</code>. Tuy nhiên P1 hiện chưa cung cấp API chuyển đổi{" "}
                        <code>hub_id</code> của xe và chưa có trạng thái <code>In Transit</code>.
                        Theo quy tắc <b>BR-OPS-11</b>, hệ thống giữ kế hoạch ở{" "}
                        <b>IN_PROGRESS (không hiển thị COMPLETED giả)</b> cho đến khi P1 xác nhận
                        cập nhật vị trí xe.
                      </p>
                    </div>
                  </div>
                )}

                {selectedPlan.sync_status === "CONFLICT" && (
                  <div className="p4-banner danger">
                    <strong>Xung đột đồng bộ P1 (CONFLICT):</strong> Trạng thái xe tại P1 đã thay
                    đổi ngoài dự kiến; cần Operator kiểm tra đối soát thủ công.
                  </div>
                )}

                {selectedPlan.status === "PROPOSED" && actor.actorRole !== "SUPERVISOR" && (
                  <div className="p4-boundary-note">
                    <strong>Phân quyền phê duyệt (RBAC):</strong> Vai trò hiện tại của bạn là{" "}
                    <b>{actor.actorRole}</b>. Quyền <code>redistribution:approve</code> thuộc về{" "}
                    <b>SUPERVISOR</b> — bạn có thể chuyển sang vai trò <b>Supervisor</b> ở thanh bên
                    trái để duyệt, hoặc bấm Duyệt ngay để kiểm chứng kiểm soát quyền 403.
                  </div>
                )}

                <div className="p4-stat-kv-grid">
                  <div className="p4-kv-box">
                    <small>Tuyến điều chuyển</small>
                    <strong>
                      {selectedPlan.source_hub_id} → {selectedPlan.target_hub_id}
                    </strong>
                    <span>Số lượng: {selectedPlan.recommended_quantity} xe</span>
                  </div>
                  <div className="p4-kv-box">
                    <small>Thời gian &amp; Tác động</small>
                    <strong>~{selectedPlan.estimated_duration_minutes} phút (Ước tính)</strong>
                    <span>
                      Giảm thiếu hụt: {selectedPlan.expected_shortage_reduction} xe · Đích:{" "}
                      {selectedPlan.projected_utilization_pct ?? "N/A"}%
                    </span>
                  </div>
                  <div className="p4-kv-box">
                    <small>Phê duyệt &amp; Điều phối</small>
                    <strong>{selectedPlan.approved_by ?? "Chưa duyệt"}</strong>
                    <span>
                      Lead: {selectedPlan.dispatch_lead ?? "Chưa xuất phát"}
                    </span>
                  </div>
                  <div className="p4-kv-box">
                    <small>Snapshot cơ sở</small>
                    <strong className="p4-mono">{selectedPlan.snapshot_id}</strong>
                    <span>Tạo lúc: {formatDateTime(selectedPlan.created_at)}</span>
                  </div>
                </div>

                {/* Action Toolbar */}
                <div className="p4-action-bar">
                  {["DRAFT", "PROPOSED", "APPROVED"].includes(selectedPlan.status) && (
                    <button className="outline-button" disabled={busy} onClick={openEditPlan}>
                      ✎ Chỉnh sửa Kế hoạch
                    </button>
                  )}

                  {selectedPlan.status === "DRAFT" && (
                    <button
                      className="p4-primary-btn"
                      disabled={busy}
                      onClick={() => setPlanActionModal("submit")}
                    >
                      → Gửi phê duyệt (Submit)
                    </button>
                  )}

                  {selectedPlan.status === "PROPOSED" && (
                    <>
                      <button
                        className="p4-primary-btn"
                        disabled={busy}
                        onClick={() => setPlanActionModal("approve")}
                      >
                        ✓ Phê duyệt (Approve)
                      </button>
                      <button
                        className="outline-button"
                        disabled={busy}
                        onClick={() => setPlanActionModal("request_changes")}
                      >
                        ↺ Yêu cầu chỉnh sửa
                      </button>
                      <button
                        className="outline-button"
                        disabled={busy}
                        onClick={() => setPlanActionModal("reject")}
                      >
                        × Từ chối (Reject)
                      </button>
                    </>
                  )}

                  {selectedPlan.status === "APPROVED" && (
                    <button
                      className="p4-primary-btn"
                      disabled={busy}
                      onClick={() => setPlanActionModal("dispatch")}
                    >
                      🚚 Xuất phát điều chuyển (Dispatch)
                    </button>
                  )}

                  {selectedPlan.status === "IN_PROGRESS" && (
                    <button
                      className="p4-primary-btn"
                      disabled={busy}
                      onClick={() => setPlanActionModal("complete")}
                    >
                      ✓ Đối soát P1 &amp; Hoàn tất Plan
                    </button>
                  )}

                  {!["COMPLETED", "CANCELLED"].includes(selectedPlan.status) && (
                    <button
                      className="outline-button"
                      disabled={busy}
                      onClick={() => setPlanActionModal("cancel")}
                    >
                      Hủy kế hoạch
                    </button>
                  )}
                </div>

                {/* TransferItem Tracking Table */}
                <div>
                  <div className="table-title">
                    <strong>
                      THEO DÕI ĐIỀU CHUYỂN TỪNG XE — TRANSFER ITEMS ({selectedPlan.items.length})
                    </strong>
                    <span>Không ghi thêm trạng thái "In Transit" vào P1 Vehicle</span>
                  </div>
                  <div className="table-scroll">
                    <table className="data-table p4-table">
                      <thead>
                        <tr>
                          <th>XE</th>
                          <th>PIN</th>
                          <th>LỘ TRÌNH</th>
                          <th>TRẠNG THÁI TRANSFER</th>
                          <th>ĐỒNG BỘ P1</th>
                          <th>THỜI GIAN ĐẾN</th>
                          <th>THAO TÁC HIỆN TRƯỜNG</th>
                        </tr>
                      </thead>
                      <tbody>
                        {selectedPlan.items.map((item) => (
                          <tr key={item.item_id}>
                            <td>
                              <strong>{item.vehicle_id}</strong>{" "}
                              <small>({item.vehicle_type})</small>
                            </td>
                            <td>{item.battery_percent}%</td>
                            <td>
                              {item.source_hub_id} → {item.target_hub_id}
                            </td>
                            <td>
                              <StatusBadge status={item.status} />
                              {item.exception_reason && (
                                <small className="p4-inline-warn"> · {item.exception_reason}</small>
                              )}
                            </td>
                            <td>
                              <StatusBadge status={item.p1_sync_status} />
                            </td>
                            <td>{formatDateTime(item.actual_arrival)}</td>
                            <td>
                              {selectedPlan.status === "IN_PROGRESS" ? (
                                <div className="p4-inline-btns">
                                  {item.status === "DISPATCHED" && (
                                    <button
                                      className="maintenance-button"
                                      disabled={busy}
                                      onClick={() => void handleItemTransition(item, "IN_PROGRESS")}
                                    >
                                      Đang di chuyển
                                    </button>
                                  )}
                                  {(item.status === "DISPATCHED" ||
                                    item.status === "IN_PROGRESS" ||
                                    item.status === "BLOCKED") && (
                                    <button
                                      className="maintenance-button restore"
                                      disabled={busy}
                                      onClick={() => void handleItemTransition(item, "ARRIVED")}
                                    >
                                      Xác nhận đến đích
                                    </button>
                                  )}
                                  {(item.status === "DISPATCHED" ||
                                    item.status === "IN_PROGRESS") && (
                                    <button
                                      className="maintenance-button"
                                      disabled={busy}
                                      onClick={() => void handleItemTransition(item, "BLOCKED")}
                                    >
                                      Báo kẹt
                                    </button>
                                  )}
                                  {item.status === "ARRIVED" && (
                                    <small className="p4-muted">Đã đến đích</small>
                                  )}
                                </div>
                              ) : (
                                <span className="no-action">—</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}
          </section>
        </div>
      )}

      {/* Create Manual Plan Dialog */}
      <ConfirmDialog
        open={manualOpen}
        title="Tạo bản nháp Kế hoạch điều phối thủ công"
        description="Hệ thống tự động kiểm tra xe đủ điều kiện (Available, pin > 25%), ngưỡng dự trữ nguồn và sức chứa Hub đích."
        confirmLabel="Tạo Bản nháp (Draft)"
        busy={busy}
        onConfirm={() => void handleCreateManualPlan()}
        onCancel={() => setManualOpen(false)}
      >
        <div className="p4-form-grid">
          <div className="p4-field p4-span-2">
            <label>Tên kế hoạch *</label>
            <input
              type="text"
              value={manualName}
              onChange={(e) => setManualName(e.target.value)}
            />
          </div>
          <div className="p4-field">
            <label>Hub nguồn (Source)</label>
            <select value={manualSource} onChange={(e) => setManualSource(e.target.value)}>
              {ACTIVE_HUBS.map((h) => (
                <option key={h} value={h}>
                  {h}
                </option>
              ))}
            </select>
          </div>
          <div className="p4-field">
            <label>Hub đích (Destination)</label>
            <select value={manualTarget} onChange={(e) => setManualTarget(e.target.value)}>
              {ACTIVE_HUBS.map((h) => (
                <option key={h} value={h}>
                  {h}
                </option>
              ))}
            </select>
          </div>
          <div className="p4-field">
            <label>Số lượng xe *</label>
            <input
              type="number"
              min={1}
              max={10}
              value={manualQty}
              onChange={(e) => setManualQty(Number(e.target.value))}
            />
          </div>
          <div className="p4-field p4-span-2">
            <label>Lý do điều phối</label>
            <textarea
              rows={2}
              value={manualReason}
              onChange={(e) => setManualReason(e.target.value)}
            />
          </div>
        </div>
      </ConfirmDialog>

      {/* Edit Plan Dialog */}
      <ConfirmDialog
        open={editOpen}
        title="Chỉnh sửa Kế hoạch điều phối"
        description="Theo BR-OPS-09: nếu chỉnh sửa một kế hoạch đã APPROVED, hệ thống sẽ tăng version và chuyển trạng thái về PROPOSED để trình phê duyệt lại."
        confirmLabel="Lưu phiên bản mới"
        busy={busy}
        onConfirm={() => void handleSaveEditPlan()}
        onCancel={() => setEditOpen(false)}
      >
        <div className="p4-form-grid">
          <div className="p4-field p4-span-2">
            <label>Tên kế hoạch *</label>
            <input type="text" value={editName} onChange={(e) => setEditName(e.target.value)} />
          </div>
          <div className="p4-field">
            <label>Hub nguồn</label>
            <select value={editSource} onChange={(e) => setEditSource(e.target.value)}>
              {ACTIVE_HUBS.map((h) => (
                <option key={h} value={h}>
                  {h}
                </option>
              ))}
            </select>
          </div>
          <div className="p4-field">
            <label>Hub đích</label>
            <select value={editTarget} onChange={(e) => setEditTarget(e.target.value)}>
              {ACTIVE_HUBS.map((h) => (
                <option key={h} value={h}>
                  {h}
                </option>
              ))}
            </select>
          </div>
          <div className="p4-field">
            <label>Số lượng xe</label>
            <input
              type="number"
              min={1}
              max={10}
              value={editQty}
              onChange={(e) => setEditQty(Number(e.target.value))}
            />
          </div>
          <div className="p4-field p4-span-2">
            <label>Lý do chỉnh sửa *</label>
            <textarea
              rows={2}
              value={editReason}
              onChange={(e) => setEditReason(e.target.value)}
            />
          </div>
        </div>
      </ConfirmDialog>

      {/* Plan Lifecycle Transition Confirmation Dialog */}
      <ConfirmDialog
        open={planActionModal !== null}
        title={
          planActionModal === "approve"
            ? "Xác nhận Phê duyệt Kế hoạch (Approve)"
            : planActionModal === "reject"
              ? "Xác nhận Từ chối Kế hoạch (Reject)"
              : planActionModal === "cancel"
                ? "Xác nhận Hủy Kế hoạch (Cancel)"
                : planActionModal === "dispatch"
                  ? "Xác nhận Xuất phát Điều chuyển (Dispatch)"
                  : planActionModal === "complete"
                    ? "Đối soát P1 & Hoàn tất Kế hoạch"
                    : "Xác nhận chuyển trạng thái Kế hoạch"
        }
        description={
          planActionModal === "approve"
            ? "Hệ thống sẽ kiểm tra quyền redistribution:approve và độ tươi của Snapshot trước khi khóa danh sách xe vào kế hoạch."
            : planActionModal === "complete"
              ? "Hệ thống chỉ chuyển sang COMPLETED khi tất cả TransferItem đã kết thúc và P1 đã xác nhận đồng bộ vị trí xe (không hiển thị Completed giả)."
              : "Hành động này sẽ được ghi nhận vào AuditLog."
        }
        confirmLabel="Xác nhận thực hiện"
        danger={planActionModal === "reject" || planActionModal === "cancel"}
        busy={busy}
        onConfirm={() => void executePlanTransition()}
        onCancel={() => setPlanActionModal(null)}
      >
        <div className="p4-form-grid">
          {planActionModal === "dispatch" && (
            <div className="p4-field p4-span-2">
              <label>Nhân sự / Đội vận chuyển phụ trách (Dispatch Lead) *</label>
              <input
                type="text"
                value={dispatchLead}
                onChange={(e) => setDispatchLead(e.target.value)}
              />
            </div>
          )}
          {(planActionModal === "reject" ||
            planActionModal === "cancel" ||
            planActionModal === "request_changes" ||
            planActionModal === "approve") && (
            <div className="p4-field p4-span-2">
              <label>
                Lý do / Ghi chú{" "}
                {planActionModal === "reject" ||
                planActionModal === "cancel" ||
                planActionModal === "request_changes"
                  ? "*"
                  : "(tùy chọn)"}
              </label>
              <textarea
                rows={2}
                value={actionReason}
                onChange={(e) => setActionReason(e.target.value)}
                placeholder="Nhập lý do phê duyệt, từ chối hoặc hủy kế hoạch…"
              />
            </div>
          )}
        </div>
      </ConfirmDialog>
    </div>
  );
}

