import { useCallback, useEffect, useState } from "react";
import {
  ScenarioTemplate,
  ScenarioTypeEnum,
  simulationApi,
  SimulationRecommendationDTO,
  SimulationResultsResponse,
  SimulationRunDTO,
} from "../src/api";
import {
  ConfirmDialog,
  formatDateTime,
  SeverityBadge,
  StatusBadge,
} from "../shared/P4Primitives";
import {
  IconAlertTriangle,
  IconCheck,
  IconClock,
  IconRefresh,
  IconSimulation,
  IconX,
} from "../shared/Icons";

type Props = {
  onOpenPlan: (planId: string) => void;
};

const ACTIVE_HUBS = [
  { id: "HUB_METRO", label: "Hub Ga Metro Suối Tiên" },
  { id: "HUB_LIBRARY", label: "Hub Thư viện Trung tâm" },
  { id: "HUB_DORM_A", label: "Hub Ký túc xá Khu A" },
  { id: "HUB_CAMPUS_EAST", label: "Hub Khu Công nghệ & Giảng đường Đông" },
];

const KPI_LABELS: Record<
  string,
  { label: string; unit: string; higherIsBetter: boolean }
> = {
  available_vehicles: { label: "Xe khả dụng cuối kỳ", unit: " xe", higherIsBetter: true },
  unmet_demand: { label: "Nhu cầu không đáp ứng (Unmet)", unit: " lượt", higherIsBetter: false },
  served_demand: { label: "Nhu cầu phục vụ thành công", unit: " lượt", higherIsBetter: true },
  rejected_returns: { label: "Trả xe bị từ chối (Đầy bãi)", unit: " lượt", higherIsBetter: false },
  effective_utilization_pct: { label: "Effective Utilization TB", unit: "%", higherIsBetter: false },
  peak_utilization_pct: { label: "Peak Utilization tối đa", unit: "%", higherIsBetter: false },
  charger_availability_pct: { label: "Tỷ lệ trụ sạc hoạt động", unit: "%", higherIsBetter: true },
  available_chargers: { label: "Trụ sạc trống cuối kỳ", unit: " trụ", higherIsBetter: true },
  faulty_chargers: { label: "Trụ sạc lỗi (Faulty)", unit: " trụ", higherIsBetter: false },
  charging_queue_length: { label: "Hàng đợi sạc (Queue)", unit: " xe", higherIsBetter: false },
  estimated_wait_minutes: { label: "Thời gian chờ sạc ước tính", unit: " phút", higherIsBetter: false },
  redistribution_needed_vehicles: {
    label: "Nhu cầu điều phối bổ sung",
    unit: " xe",
    higherIsBetter: false,
  },
};

export function SimulationWorkspace({ onOpenPlan }: Props) {
  const [viewTab, setViewTab] = useState<"builder" | "results">("builder");

  const [templates, setTemplates] = useState<ScenarioTemplate[]>([]);
  const [runs, setRuns] = useState<SimulationRunDTO[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [results, setResults] = useState<SimulationResultsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [resultsLoading, setResultsLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  // Scenario Builder Form State
  const [selectedTemplateId, setSelectedTemplateId] = useState("TPL-DEMAND-SURGE");
  const [scenarioName, setScenarioName] = useState("Cao điểm tan học tại Ga Metro (+120% cầu)");
  const [scenarioType, setScenarioType] = useState<ScenarioTypeEnum>("DEMAND_SURGE");
  const [scenarioDesc, setScenarioDesc] = useState(
    "Mô phỏng lượng sinh viên đặt xe tăng đột biến khi tàu Metro cập bến giờ cao điểm chiều.",
  );
  const [targetHubs, setTargetHubs] = useState<string[]>(["HUB_METRO", "HUB_LIBRARY"]);
  const [startOffset, setStartOffset] = useState(10);
  const [durationMin, setDurationMin] = useState(60);
  const [horizonMin, setHorizonMin] = useState(120);
  const [stepMin, setStepMin] = useState(10);
  const [demandPct, setDemandPct] = useState(120);
  const [chargingPct, setChargingPct] = useState(20);
  const [vehFailures, setVehFailures] = useState(0);
  const [chgFailures, setChgFailures] = useState(0);
  const [bayClosures, setBayClosures] = useState(0);
  const [clusterInflow, setClusterInflow] = useState(0);
  const [reuseSnapshotId, setReuseSnapshotId] = useState("");
  const [deferExecution, setDeferExecution] = useState(false);

  // Decision Form State
  const [decisionType, setDecisionType] = useState("ADOPT_MITIGATION");
  const [decisionRecId, setDecisionRecId] = useState<string>("");
  const [decisionNote, setDecisionNote] = useState("");

  // Cancel Run Dialog
  const [cancelTargetRun, setCancelTargetRun] = useState<SimulationRunDTO | null>(null);
  const [cancelReason, setCancelReason] = useState("Operator chủ động hủy kịch bản đang chờ.");

  // Create Plan Draft Dialog
  const [draftRecTarget, setDraftRecTarget] = useState<SimulationRecommendationDTO | null>(null);
  const [draftPlanName, setDraftPlanName] = useState("");
  const [draftPlanReason, setDraftPlanReason] = useState("");
  const [createdDraftPlanId, setCreatedDraftPlanId] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [tpls, runRows] = await Promise.all([
        simulationApi.templates(),
        simulationApi.listRuns(30),
      ]);
      setTemplates(tpls);
      setRuns(runRows);
      const firstCompleted = runRows.find((r) => r.status === "COMPLETED");
      if (firstCompleted && !selectedRunId) {
        setSelectedRunId(firstCompleted.run_id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải What-if Simulation Workspace.");
    } finally {
      setLoading(false);
    }
  }, [selectedRunId]);

  const loadRunResults = useCallback(async (runId: string) => {
    setResultsLoading(true);
    setError("");
    try {
      const res = await simulationApi.getResults(runId);
      setResults(res);
      if (res.recommendations.length > 0) {
        setDecisionRecId(res.recommendations[0].recommendation_id);
      } else {
        setDecisionRecId("");
      }
    } catch (err) {
      setResults(null);
      setError(err instanceof Error ? err.message : "Không thể tải kết quả Simulation.");
    } finally {
      setResultsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  useEffect(() => {
    if (selectedRunId) {
      const runObj = runs.find((r) => r.run_id === selectedRunId);
      if (!runObj || runObj.status === "COMPLETED") {
        void loadRunResults(selectedRunId);
      } else {
        setResults(null);
      }
    }
  }, [selectedRunId, runs, loadRunResults]);

  const applyTemplate = (tpl: ScenarioTemplate) => {
    setSelectedTemplateId(tpl.template_id);
    setScenarioName(tpl.name);
    setScenarioType(tpl.scenario_type);
    setScenarioDesc(tpl.description);
    setTargetHubs(tpl.default_target_hub_ids);
    setStartOffset(tpl.start_offset_minutes);
    setDurationMin(tpl.duration_minutes);
    setHorizonMin(tpl.horizon_minutes);
    setStepMin(tpl.step_minutes);
    setDemandPct(tpl.parameters.demand_increase_pct ?? 0);
    setChargingPct(tpl.parameters.charging_demand_increase_pct ?? 0);
    setVehFailures(tpl.parameters.vehicle_failures ?? 0);
    setChgFailures(tpl.parameters.charger_failures ?? 0);
    setBayClosures(tpl.parameters.unavailable_parking_spaces ?? 0);
    setClusterInflow(tpl.parameters.clustering_inflow_vehicles ?? 0);
  };

  const toggleHub = (hubId: string) => {
    setTargetHubs((prev) =>
      prev.includes(hubId) ? prev.filter((id) => id !== hubId) : [...prev, hubId],
    );
  };

  const handleRunSimulation = async () => {
    if (!scenarioName.trim()) {
      setError("Vui lòng nhập tên kịch bản mô phỏng.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const created = await simulationApi.createAndRun({
        name: scenarioName.trim(),
        scenario_type: scenarioType,
        description: scenarioDesc.trim() || undefined,
        target_hub_ids: targetHubs,
        start_offset_minutes: startOffset,
        duration_minutes: durationMin,
        horizon_minutes: horizonMin,
        step_minutes: stepMin,
        parameters: {
          demand_increase_pct: demandPct,
          charging_demand_increase_pct: chargingPct,
          vehicle_failures: vehFailures,
          charger_failures: chgFailures,
          unavailable_parking_spaces: bayClosures,
          clustering_inflow_vehicles: clusterInflow,
        },
        snapshot_id: reuseSnapshotId.trim() || undefined,
        defer_execution: deferExecution,
      });

      const updatedRuns = await simulationApi.listRuns(30);
      setRuns(updatedRuns);

      if (created.status === "COMPLETED") {
        setSelectedRunId(created.run_id);
        await loadRunResults(created.run_id);
        setViewTab("results");
        setToast(
          `Đã hoàn tất mô phỏng ${created.run_id} trong ${created.execution_ms ?? 0}ms (Isolation Verified: ${created.isolation_verified ? "TRUE" : "FALSE"}).`,
        );
      } else {
        setToast(`Đã đưa kịch bản ${created.run_id} vào trạng thái ${created.status}.`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chạy mô phỏng thất bại.");
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmCancelRun = async () => {
    if (!cancelTargetRun) return;
    setBusy(true);
    setError("");
    try {
      const cancelled = await simulationApi.cancelRun(cancelTargetRun.run_id, cancelReason.trim());
      setCancelTargetRun(null);
      setToast(`Đã hủy kịch bản ${cancelled.run_id} (${cancelled.status}).`);
      const updatedRuns = await simulationApi.listRuns(30);
      setRuns(updatedRuns);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể hủy kịch bản.");
    } finally {
      setBusy(false);
    }
  };

  const handleSaveDecision = async () => {
    if (!results) return;
    if (!decisionNote.trim()) {
      setError("Vui lòng nhập ghi chú quyết định (decision_note) trước khi lưu.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await simulationApi.saveDecision(results.run.run_id, {
        decision_type: decisionType,
        decision_note: decisionNote.trim(),
        selected_recommendation_id: decisionRecId || null,
      });
      setDecisionNote("");
      setToast("Đã lưu Quyết định vận hành (SimulationDecision) và ghi nhận AuditLog.");
      await loadRunResults(results.run.run_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể lưu quyết định.");
    } finally {
      setBusy(false);
    }
  };

  const openDraftPlanModal = (rec: SimulationRecommendationDTO) => {
    setDraftRecTarget(rec);
    setDraftPlanName(`[What-if Draft] ${rec.title}`);
    setDraftPlanReason(
      `Khởi tạo bản nháp từ kịch bản What-if ${results?.run.run_id ?? ""}: ${rec.rationale}`,
    );
  };

  const handleConfirmCreatePlanDraft = async () => {
    if (!results || !draftRecTarget) return;
    setBusy(true);
    setError("");
    try {
      const plan = await simulationApi.createPlanDraft(
        results.run.run_id,
        draftRecTarget.recommendation_id,
        {
          name: draftPlanName.trim() || undefined,
          reason: draftPlanReason.trim(),
        },
      );
      setDraftRecTarget(null);
      setCreatedDraftPlanId(plan.plan_id);
      setToast(
        `Đã tạo RedistributionPlan ${plan.plan_id} ở trạng thái DRAFT (tái kiểm tra trên Snapshot thực tế mới nhất, không tự động thực thi).`,
      );
      await loadRunResults(results.run.run_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tạo bản nháp kế hoạch.");
    } finally {
      setBusy(false);
    }
  };

  const handleExport = async (fmt: "json" | "csv" | "markdown") => {
    if (!results) return;
    try {
      await simulationApi.downloadExport(results.run.run_id, fmt);
      setToast(`Đã xuất báo cáo định dạng ${fmt.toUpperCase()}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể xuất báo cáo.");
    }
  };

  return (
    <div className="p4-stack">
      <div className="operator-title-row">
        <div>
          <div className="eyebrow">
            <span className="eyebrow-line" /> WHAT-IF SIMULATION ENGINE (UC-P4-05 & UC-P4-06)
          </div>
          <h1>
            Mô phỏng <em>What-if &amp; Ra quyết định.</em>
          </h1>
          <p>
            Chụp Snapshot bất biến từ P1/P2/P3, thực thi kịch bản giả định trong không gian cô lập
            tuyệt đối (Hypothetical Workspace) và đối chiếu Baseline vs Scenario.
          </p>
        </div>
        <div className="tab-switch">
          <button
            className={viewTab === "builder" ? "current" : ""}
            onClick={() => setViewTab("builder")}
          >
            1. Cấu hình &amp; Chạy kịch bản (UC-P4-05)
          </button>
          <button
            className={viewTab === "results" ? "current" : ""}
            onClick={() => setViewTab("results")}
          >
            2. Phân tích Kết quả &amp; Quyết định (UC-P4-06)
          </button>
        </div>
      </div>

      {toast && (
        <div className="p4-banner good">
          <span>✓ {toast}</span>
          <div className="p4-inline-btns">
            {createdDraftPlanId && (
              <button
                className="p4-primary-btn"
                onClick={() => onOpenPlan(createdDraftPlanId)}
              >
                → Mở Plan {createdDraftPlanId}
              </button>
            )}
            <button className="p4-link-btn" onClick={() => setToast("")}>
              Đóng
            </button>
          </div>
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

      {viewTab === "builder" ? (
        <>
          {/* Scenario Templates */}
          <section className="content-panel p4-panel">
            <div className="panel-heading">
              <div>
                <span className="section-kicker">5 SCENARIO TEMPLATES + CUSTOM</span>
                <h2>Chọn mẫu kịch bản What-if</h2>
              </div>
              <span className="unit-label">ISOLATION GUARANTEED (0 OPERATIONAL WRITES)</span>
            </div>

            {loading && !templates.length ? (
              <div className="loading-state">
                <span className="spinner" /> Đang tải mẫu kịch bản…
              </div>
            ) : (
              <div className="p4-template-grid">
                {templates.map((tpl) => (
                  <button
                    key={tpl.template_id}
                    className={`p4-template-card ${
                      selectedTemplateId === tpl.template_id ? "selected" : ""
                    }`}
                    onClick={() => applyTemplate(tpl)}
                  >
                    <span className="p4-mono">{tpl.scenario_type}</span>
                    <strong>{tpl.name}</strong>
                    <small>{tpl.description}</small>
                  </button>
                ))}
                <button
                  className={`p4-template-card ${selectedTemplateId === "CUSTOM" ? "selected" : ""}`}
                  onClick={() => {
                    setSelectedTemplateId("CUSTOM");
                    setScenarioType("CUSTOM");
                    setScenarioName("Kịch bản tổ hợp đa biến tùy chỉnh");
                  }}
                >
                  <span className="p4-mono">CUSTOM</span>
                  <strong>Custom Multi-Factor Scenario</strong>
                  <small>
                    Tự do kết hợp tăng cầu, hỏng xe, hỏng trụ sạc, đóng chỗ đỗ và dồn ứ phương tiện.
                  </small>
                </button>
              </div>
            )}
          </section>

          {/* Configuration Form & Run History */}
          <div className="p4-master-detail">
            <section className="content-panel p4-panel">
              <div className="panel-heading">
                <div>
                  <span className="section-kicker">RUN HISTORY</span>
                  <h2>Lịch sử chạy ({runs.length})</h2>
                </div>
                <button className="outline-button" onClick={() => void loadWorkspace()}>
                  ↻
                </button>
              </div>
              {!runs.length ? (
                <div className="empty-state">
                  <small>Chưa có lượt chạy mô phỏng nào.</small>
                </div>
              ) : (
                <div className="p4-list-cards">
                  {runs.map((r) => (
                    <div
                      key={r.run_id}
                      className={`p4-list-card ${selectedRunId === r.run_id ? "selected" : ""}`}
                    >
                      <div className="p4-list-card-top">
                        <span className="p4-mono">{r.run_id}</span>
                        <StatusBadge status={r.status} />
                      </div>
                      <strong>{r.scenario.name}</strong>
                      <div className="p4-list-card-meta">
                        <span>{r.scenario.scenario_type}</span>
                        {r.execution_ms != null && <span>· {r.execution_ms}ms</span>}
                        {r.isolation_verified && (
                          <span className="p4-occ-pill">✓ Isolated</span>
                        )}
                      </div>
                      <div className="p4-inline-btns" style={{ marginTop: "8px" }}>
                        {r.status === "COMPLETED" && (
                          <button
                            className="maintenance-button restore"
                            onClick={() => {
                              setSelectedRunId(r.run_id);
                              setViewTab("results");
                            }}
                          >
                            Xem kết quả →
                          </button>
                        )}
                        <button
                          className="maintenance-button"
                          onClick={() => setReuseSnapshotId(r.snapshot_id)}
                          title="Dùng chung Snapshot để so sánh công bằng"
                        >
                          Dùng lại Snapshot
                        </button>
                        {(r.status === "QUEUED" || r.status === "RUNNING") && (
                          <button
                            className="maintenance-button"
                            onClick={() => setCancelTargetRun(r)}
                          >
                            Hủy (Cancel)
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="content-panel p4-panel">
              <div className="panel-heading">
                <div>
                  <span className="section-kicker">SCENARIO CONFIGURATION</span>
                  <h2>Tham số kịch bản giả định</h2>
                </div>
              </div>

              <div className="p4-boundary-note" style={{ marginBottom: "14px" }}>
                <strong>Cam kết cô lập Simulation (Simulation Isolation):</strong> Kịch bản chỉ chạy
                trên bản sao bộ nhớ <code>HypotheticalWorkspace</code> từ Snapshot bất biến; tuyệt
                đối <b>không ghi vào bảng Hub, Vehicle, Reservation, Charging Session hay Queue</b>{" "}
                thật, và kiểm chứng mã băm SHA-256 trước/sau khi chạy.
              </div>

              <div className="p4-form-grid">
                <div className="p4-field p4-span-2">
                  <label>Tên kịch bản *</label>
                  <input
                    type="text"
                    value={scenarioName}
                    onChange={(e) => setScenarioName(e.target.value)}
                  />
                </div>

                <div className="p4-field p4-span-2">
                  <label>Mô tả giả thuyết</label>
                  <textarea
                    rows={2}
                    value={scenarioDesc}
                    onChange={(e) => setScenarioDesc(e.target.value)}
                  />
                </div>

                <div className="p4-field p4-span-2">
                  <label>Phạm vi Hub áp dụng (Không chọn = Toàn mạng lưới Active)</label>
                  <div className="p4-chip-wrap">
                    {ACTIVE_HUBS.map((h) => (
                      <button
                        type="button"
                        key={h.id}
                        className={`p4-toggle-chip ${
                          targetHubs.includes(h.id) ? "active" : ""
                        }`}
                        onClick={() => toggleHub(h.id)}
                      >
                        {targetHubs.includes(h.id) ? "✓ " : ""}
                        {h.id}
                      </button>
                    ))}
                    <button
                      type="button"
                      className="p4-link-btn"
                      onClick={() => setTargetHubs([])}
                    >
                      Chọn toàn mạng
                    </button>
                  </div>
                </div>

                <div className="p4-field">
                  <label>Start Offset (phút từ t=0)</label>
                  <input
                    type="number"
                    min={0}
                    max={180}
                    value={startOffset}
                    onChange={(e) => setStartOffset(Number(e.target.value))}
                  />
                </div>
                <div className="p4-field">
                  <label>Duration sự kiện (phút)</label>
                  <input
                    type="number"
                    min={5}
                    max={360}
                    value={durationMin}
                    onChange={(e) => setDurationMin(Number(e.target.value))}
                  />
                </div>
                <div className="p4-field">
                  <label>Simulation Horizon (phút)</label>
                  <input
                    type="number"
                    min={15}
                    max={360}
                    value={horizonMin}
                    onChange={(e) => setHorizonMin(Number(e.target.value))}
                  />
                </div>
                <div className="p4-field">
                  <label>Time Step Δt (phút)</label>
                  <select value={stepMin} onChange={(e) => setStepMin(Number(e.target.value))}>
                    <option value={5}>5 phút</option>
                    <option value={10}>10 phút</option>
                    <option value={15}>15 phút</option>
                    <option value={30}>30 phút</option>
                  </select>
                </div>

                <div className="p4-field">
                  <label>Tăng nhu cầu mượn xe (%)</label>
                  <input
                    type="number"
                    min={-90}
                    max={500}
                    value={demandPct}
                    onChange={(e) => setDemandPct(Number(e.target.value))}
                  />
                </div>
                <div className="p4-field">
                  <label>Tăng nhu cầu sạc điện (%)</label>
                  <input
                    type="number"
                    min={-90}
                    max={500}
                    value={chargingPct}
                    onChange={(e) => setChargingPct(Number(e.target.value))}
                  />
                </div>
                <div className="p4-field">
                  <label>Số xe hỏng đột xuất / Hub</label>
                  <input
                    type="number"
                    min={0}
                    max={20}
                    value={vehFailures}
                    onChange={(e) => setVehFailures(Number(e.target.value))}
                  />
                </div>
                <div className="p4-field">
                  <label>Số trụ sạc lỗi / Hub</label>
                  <input
                    type="number"
                    min={0}
                    max={10}
                    value={chgFailures}
                    onChange={(e) => setChgFailures(Number(e.target.value))}
                  />
                </div>
                <div className="p4-field">
                  <label>Chỗ đỗ tạm đóng (Capacity Stress)</label>
                  <input
                    type="number"
                    min={0}
                    max={20}
                    value={bayClosures}
                    onChange={(e) => setBayClosures(Number(e.target.value))}
                  />
                </div>
                <div className="p4-field">
                  <label>Xe dồn về Hub đích (Clustering)</label>
                  <input
                    type="number"
                    min={0}
                    max={20}
                    value={clusterInflow}
                    onChange={(e) => setClusterInflow(Number(e.target.value))}
                  />
                </div>

                <div className="p4-field">
                  <label>Tái sử dụng Snapshot ID (tùy chọn)</label>
                  <input
                    type="text"
                    placeholder="Để trống để chụp Snapshot mới nhất"
                    value={reuseSnapshotId}
                    onChange={(e) => setReuseSnapshotId(e.target.value)}
                  />
                </div>

                <div className="p4-field p4-checkbox-field">
                  <label>
                    <input
                      type="checkbox"
                      checked={deferExecution}
                      onChange={(e) => setDeferExecution(e.target.checked)}
                    />{" "}
                    Xếp hàng chờ (QUEUED) — dùng để kiểm thử Hủy kịch bản (Cancel Run)
                  </label>
                </div>
              </div>

              <div className="p4-rec-actions" style={{ marginTop: "16px" }}>
                <button
                  className="p4-primary-btn"
                  disabled={busy}
                  onClick={() => void handleRunSimulation()}
                >
                  {busy
                    ? "Đang thực thi mô phỏng…"
                    : deferExecution
                      ? "+ Đưa vào hàng đợi (Queue Run)"
                      : "▶ Chạy mô phỏng What-if ngay"}
                </button>
              </div>
            </section>
          </div>
        </>
      ) : (
        /* UC-P4-06: Simulation Results & Decision */
        <div className="p4-stack">
          <div className="content-panel p4-filter-bar">
            <div className="p4-filter-group p4-grow">
              <label>CHỌN LƯỢT CHẠY ĐÃ HOÀN TẤT</label>
              <select
                value={selectedRunId ?? ""}
                onChange={(e) => setSelectedRunId(e.target.value)}
              >
                {runs
                  .filter((r) => r.status === "COMPLETED")
                  .map((r) => (
                    <option key={r.run_id} value={r.run_id}>
                      {r.run_id} — {r.scenario.name} ({r.scenario.scenario_type})
                    </option>
                  ))}
              </select>
            </div>
            {results && (
              <div className="p4-inline-btns">
                <button className="outline-button" onClick={() => void handleExport("json")}>
                  ⬇ Export JSON
                </button>
                <button className="outline-button" onClick={() => void handleExport("csv")}>
                  ⬇ Export CSV
                </button>
                <button className="outline-button" onClick={() => void handleExport("markdown")}>
                  ⬇ Export Markdown
                </button>
              </div>
            )}
          </div>

          {resultsLoading ? (
            <div className="loading-state">
              <span className="spinner" /> Đang tải kết quả đối chiếu Baseline vs Scenario…
            </div>
          ) : !results ? (
            <div className="empty-state">
              <span>◷</span>
              <strong>Chưa có kết quả mô phỏng để hiển thị</strong>
              <small>Hãy chạy một kịch bản ở tab 1 để xem phân tích Baseline vs Scenario.</small>
            </div>
          ) : (
            <>
              {/* Isolation Proof & Snapshot Banner */}
              <div className="content-panel p4-panel">
                <div className="p4-snapshot-strip">
                  <span>
                    Run: <b className="p4-mono">{results.run.run_id}</b>
                  </span>
                  <span>
                    Snapshot: <b className="p4-mono">{results.run.snapshot_id}</b>
                  </span>
                  <span>Engine: {results.run.engine_version}</span>
                  <span>
                    SHA-256 Pre/Post:{" "}
                    <code className="p4-mono">
                      {results.run.pre_run_source_hash.slice(0, 10)}… =={" "}
                      {(results.run.post_run_source_hash ?? "").slice(0, 10)}…
                    </code>
                  </span>
                  <StatusBadge
                    status={results.run.isolation_verified ? "COMPLETED" : "CONFLICT"}
                  />
                </div>
                <p className="p4-desc" style={{ marginTop: "8px", marginBottom: 0 }}>
                  <b>Trạng thái đồng bộ thực tế:</b> {results.revalidation_notice}
                </p>
              </div>

              {/* Network-Level KPI Comparison Grid */}
              <section className="content-panel p4-panel">
                <div className="panel-heading">
                  <div>
                    <span className="section-kicker">NETWORK-LEVEL KPI COMPARISON</span>
                    <h2>So sánh chỉ số toàn mạng: Baseline vs Scenario</h2>
                  </div>
                </div>
                <div className="p4-sim-kpi-grid">
                  {Object.entries(KPI_LABELS).map(([key, meta]) => {
                    const baseVal = results.baseline_kpis[key] ?? 0;
                    const scenVal = results.scenario_kpis[key] ?? 0;
                    const delta = results.deltas[key] ?? 0;
                    const isNeutral = delta === 0;
                    const isPositiveImpact = meta.higherIsBetter ? delta > 0 : delta < 0;
                    const deltaClass = isNeutral
                      ? "neutral"
                      : isPositiveImpact
                        ? "good"
                        : "bad";
                    return (
                      <div key={key} className="p4-sim-kpi-card">
                        <small>{meta.label}</small>
                        <div className="p4-sim-kpi-values">
                          <div>
                            <span>Baseline</span>
                            <strong>
                              {baseVal}
                              {meta.unit}
                            </strong>
                          </div>
                          <span className="p4-arrow">→</span>
                          <div>
                            <span>Scenario</span>
                            <strong>
                              {scenVal}
                              {meta.unit}
                            </strong>
                          </div>
                        </div>
                        <div className={`p4-delta-pill ${deltaClass}`}>
                          Delta: {delta > 0 ? `+${delta}` : delta}
                          {meta.unit}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </section>

              {/* Hub-Level Impact Comparison */}
              <section className="content-panel p4-panel">
                <div className="panel-heading">
                  <div>
                    <span className="section-kicker">HUB-LEVEL IMPACT BREAKDOWN</span>
                    <h2>Tác động chi tiết theo từng Hub</h2>
                  </div>
                </div>
                <div className="table-scroll">
                  <table className="data-table p4-table">
                    <thead>
                      <tr>
                        <th>HUB</th>
                        <th>XE KHẢ DỤNG (B → S)</th>
                        <th>UNMET DEMAND (B → S)</th>
                        <th>PEAK UTILIZATION (B → S)</th>
                        <th>TRỤ SẠC TRỐNG / LỖI (S)</th>
                        <th>CHARGING QUEUE (B → S)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {results.hub_impacts.map((h) => (
                        <tr key={h.hub_id}>
                          <td>
                            <div className="vehicle-name">
                              <strong>{h.hub_name}</strong>
                              <small>
                                {h.hub_id} · {h.active ? "Active" : "Inactive"}
                              </small>
                            </div>
                          </td>
                          <td>
                            {h.baseline.available_vehicles} →{" "}
                            <strong>{h.scenario.available_vehicles}</strong>{" "}
                            <small>
                              ({h.delta.available_vehicles >= 0 ? "+" : ""}
                              {h.delta.available_vehicles})
                            </small>
                          </td>
                          <td>
                            {h.baseline.unmet_demand} →{" "}
                            <strong
                              className={
                                h.scenario.unmet_demand > h.baseline.unmet_demand
                                  ? "p4-inline-warn"
                                  : ""
                              }
                            >
                              {h.scenario.unmet_demand}
                            </strong>{" "}
                            <small>
                              ({h.delta.unmet_demand >= 0 ? "+" : ""}
                              {h.delta.unmet_demand})
                            </small>
                          </td>
                          <td>
                            {h.baseline.peak_utilization_pct}% →{" "}
                            <strong>{h.scenario.peak_utilization_pct}%</strong>
                          </td>
                          <td>
                            {h.scenario.available_chargers} trống /{" "}
                            {h.scenario.faulty_chargers > 0 ? (
                              <span className="p4-inline-warn">
                                {h.scenario.faulty_chargers} lỗi
                              </span>
                            ) : (
                              "0 lỗi"
                            )}
                          </td>
                          <td>
                            {h.baseline.charging_queue} → <strong>{h.scenario.charging_queue}</strong>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              {/* Time-Step Progression Table */}
              <section className="content-panel p4-panel">
                <div className="panel-heading">
                  <div>
                    <span className="section-kicker">DISCRETE TIME-STEP TRAJECTORY</span>
                    <h2>Diễn biến theo từng bước thời gian ({results.timeline_series.length} mốc)</h2>
                  </div>
                </div>
                <div className="table-scroll">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>PHÚT (t)</th>
                        <th>XE KHẢ DỤNG (BASE / SCEN)</th>
                        <th>UNMET TÍCH LŨY (BASE / SCEN)</th>
                        <th>PEAK UTILIZATION (BASE / SCEN)</th>
                        <th>QUEUE SẠC (BASE / SCEN)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {results.timeline_series.map((step) => (
                        <tr key={step.minute}>
                          <td className="p4-mono">t = +{step.minute}m</td>
                          <td>
                            {step.baseline.available_vehicles} /{" "}
                            <strong>{step.scenario.available_vehicles}</strong>
                          </td>
                          <td>
                            {step.baseline.unmet_demand_cumulative} /{" "}
                            <strong
                              className={
                                step.scenario.unmet_demand_cumulative >
                                step.baseline.unmet_demand_cumulative
                                  ? "p4-inline-warn"
                                  : ""
                              }
                            >
                              {step.scenario.unmet_demand_cumulative}
                            </strong>
                          </td>
                          <td>
                            {step.baseline.peak_utilization_pct}% /{" "}
                            <strong>{step.scenario.peak_utilization_pct}%</strong>
                          </td>
                          <td>
                            {step.baseline.charging_queue} /{" "}
                            <strong>{step.scenario.charging_queue}</strong>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              {/* Explainable Recommendations + Operator Decision */}
              <div className="p4-two-col">
                <section className="content-panel p4-panel">
                  <div className="panel-heading">
                    <div>
                      <span className="section-kicker">EXPLAINABLE RECOMMENDATIONS</span>
                      <h2>Khuyến nghị từ mô phỏng ({results.recommendations.length})</h2>
                    </div>
                  </div>
                  <div className="p4-boundary-note" style={{ marginBottom: "12px" }}>
                    <strong>Không tự động thực thi (BR-OPS-10):</strong> Khuyến nghị chỉ tạo{" "}
                    <b>Redistribution Plan Draft</b> trên Snapshot thực tế mới nhất để Operator và
                    Supervisor rà soát.
                  </div>

                  <div className="p4-stack">
                    {results.recommendations.map((rec) => (
                      <div key={rec.recommendation_id} className="p4-rec-card">
                        <div className="p4-inline-badges">
                          <SeverityBadge severity={rec.priority_label} />
                          <span className="p4-mono">{rec.recommendation_type}</span>
                          <StatusBadge status={rec.status} />
                        </div>
                        <h3 style={{ margin: "8px 0 4px" }}>{rec.title}</h3>
                        <p className="p4-desc">{rec.rationale}</p>

                        <div className="p4-subbox">
                          <strong>Expected Impact &amp; Metrics:</strong>
                          <pre className="p4-json-pre">
                            {JSON.stringify(
                              {
                                input_metrics: rec.input_metrics,
                                expected_impact: rec.expected_impact,
                              },
                              null,
                              2,
                            )}
                          </pre>
                        </div>

                        <div className="p4-checks-list" style={{ marginTop: "8px" }}>
                          {rec.constraint_checks.map((ck) => (
                            <div key={ck.code} className="p4-check-item">
                              <span className={ck.passed ? "pass" : "fail"}>
                                {ck.passed ? "✓" : "!"}
                              </span>
                              <b>{ck.code}:</b> <span>{ck.detail}</span>
                            </div>
                          ))}
                        </div>

                        <div className="p4-rec-actions">
                          {rec.linked_plan_id ? (
                            <button
                              className="p4-primary-btn"
                              onClick={() => onOpenPlan(rec.linked_plan_id!)}
                            >
                              → Mở Plan nháp {rec.linked_plan_id}
                            </button>
                          ) : (
                            rec.recommendation_type === "REDISTRIBUTION" && (
                              <button
                                className="p4-primary-btn"
                                disabled={busy}
                                onClick={() => openDraftPlanModal(rec)}
                              >
                                + Tạo Redistribution Plan Draft
                              </button>
                            )
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </section>

                <section className="content-panel p4-panel">
                  <div className="panel-heading">
                    <div>
                      <span className="section-kicker">OPERATOR DECISION RECORD</span>
                      <h2>Lưu quyết định đánh giá ({results.decisions.length})</h2>
                    </div>
                  </div>

                  <div className="p4-form-grid">
                    <div className="p4-field p4-span-2">
                      <label>Loại quyết định</label>
                      <select
                        value={decisionType}
                        onChange={(e) => setDecisionType(e.target.value)}
                      >
                        <option value="ADOPT_MITIGATION">
                          ADOPT_MITIGATION — Chấp thuận chuẩn bị phương án ứng phó
                        </option>
                        <option value="RECORD_ASSESSMENT">
                          RECORD_ASSESSMENT — Ghi nhận kết quả đánh giá rủi ro
                        </option>
                        <option value="DEFER_ACTION">
                          DEFER_ACTION — Chưa cần hành động ngay, tiếp tục theo dõi
                        </option>
                      </select>
                    </div>
                    <div className="p4-field p4-span-2">
                      <label>Khuyến nghị liên kết (tùy chọn)</label>
                      <select
                        value={decisionRecId}
                        onChange={(e) => setDecisionRecId(e.target.value)}
                      >
                        <option value="">Không chọn khuyến nghị cụ thể</option>
                        {results.recommendations.map((r) => (
                          <option key={r.recommendation_id} value={r.recommendation_id}>
                            [{r.recommendation_type}] {r.title}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="p4-field p4-span-2">
                      <label>Ghi chú quyết định của Operator *</label>
                      <textarea
                        rows={3}
                        value={decisionNote}
                        onChange={(e) => setDecisionNote(e.target.value)}
                        placeholder="Ghi rõ nhận định KPI, phương án chọn và điều kiện kích hoạt…"
                      />
                    </div>
                  </div>
                  <div className="p4-rec-actions" style={{ marginTop: "12px" }}>
                    <button
                      className="p4-primary-btn"
                      disabled={busy}
                      onClick={() => void handleSaveDecision()}
                    >
                      ✓ Lưu Quyết định &amp; Ghi AuditLog
                    </button>
                  </div>

                  {results.decisions.length > 0 && (
                    <div style={{ marginTop: "18px" }}>
                      <div className="table-title">
                        <strong>LỊCH SỬ QUYẾT ĐỊNH ĐÃ LƯU</strong>
                      </div>
                      <div className="p4-timeline">
                        {results.decisions.map((d) => (
                          <div key={d.decision_id} className="p4-timeline-item">
                            <div className="p4-timeline-dot" />
                            <div className="p4-timeline-content">
                              <div className="p4-timeline-head">
                                <strong>{d.decision_type}</strong>
                                <span>
                                  · {d.actor_name} ({d.actor_id})
                                </span>
                                <small>{formatDateTime(d.created_at)}</small>
                              </div>
                              <p>{d.decision_note}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </section>
              </div>
            </>
          )}
        </div>
      )}

      {/* Cancel Run Confirm Dialog */}
      <ConfirmDialog
        open={cancelTargetRun !== null}
        title="Xác nhận hủy lượt chạy mô phỏng"
        description={`Hủy kịch bản ${cancelTargetRun?.run_id ?? ""} và giải phóng tài nguyên giả định mà không ảnh hưởng dữ liệu vận hành.`}
        confirmLabel="Hủy kịch bản"
        danger
        busy={busy}
        onConfirm={() => void handleConfirmCancelRun()}
        onCancel={() => setCancelTargetRun(null)}
      >
        <div className="p4-field">
          <label>Lý do hủy *</label>
          <input
            type="text"
            value={cancelReason}
            onChange={(e) => setCancelReason(e.target.value)}
          />
        </div>
      </ConfirmDialog>

      {/* Create Draft Plan from Recommendation Confirm Dialog */}
      <ConfirmDialog
        open={draftRecTarget !== null}
        title="Khởi tạo Redistribution Plan Draft từ Simulation"
        description="Hệ thống sẽ chụp một Snapshot thực tế mới nhất từ P1 để kiểm tra lại điều kiện xe khả dụng và tạo Kế hoạch ở trạng thái DRAFT (tuyệt đối không tự động phê duyệt hoặc điều xe)."
        confirmLabel="Tạo Plan Draft"
        busy={busy}
        onConfirm={() => void handleConfirmCreatePlanDraft()}
        onCancel={() => setDraftRecTarget(null)}
      >
        <div className="p4-form-grid">
          <div className="p4-field p4-span-2">
            <label>Tên bản nháp kế hoạch</label>
            <input
              type="text"
              value={draftPlanName}
              onChange={(e) => setDraftPlanName(e.target.value)}
            />
          </div>
          <div className="p4-field p4-span-2">
            <label>Lý do khởi tạo *</label>
            <textarea
              rows={2}
              value={draftPlanReason}
              onChange={(e) => setDraftPlanReason(e.target.value)}
            />
          </div>
        </div>
      </ConfirmDialog>
    </div>
  );
}

