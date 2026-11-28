/** P4: A freezes a snapshot; B only changes explicit pre-transfers on that snapshot. */
import { useState } from "react";
import { api, formatTime, number, query } from "../shared/api";
import type { JsonRecord } from "../shared/api";
import type { PageProps } from "../shared/view";
import { useResource } from "../shared/hooks";
import {
  Button,
  Empty,
  ErrorState,
  Field,
  Icon,
  JsonDetails,
  Kpi,
  LineChart,
  Loading,
  Notice,
  PageTitle,
  Panel,
  Status,
} from "../shared/ui";

const metricNames: Record<string, string> = {
  available_vehicles: "Xe có thể thuê",
  served_demand: "Nhu cầu đã phục vụ",
  unmet_demand: "Nhu cầu chưa đáp ứng",
  rejected_returns: "Lượt trả bị từ chối",
  charging_queue_length: "Lượt chờ sạc",
  faulty_charging_points: "Cổng sạc hỏng",
  estimated_wait_minutes: "Chờ sạc dự kiến",
  effective_utilization_percent: "Sử dụng hiệu dụng",
  peak_utilization_percent: "Mức sử dụng Hub cao nhất",
};
const parameterNames: Record<string, string> = {
  demand_increase_percent: "Mức tăng nhu cầu (%)",
  closed_parking_spaces: "Số chỗ đỗ đóng",
  charging_demand_increase_percent: "Mức tăng nhu cầu sạc (%)",
  failed_charging_points: "Số cổng hỏng",
  clustering_vehicle_count: "Số xe tập trung",
};
type Intervention = {
  source_hub_id: string;
  target_hub_id: string;
  quantity: number;
  apply_at_minute: number;
};
type Template = { scenario_type: string; title: string; default_parameters: JsonRecord };
export default function Simulation(props: PageProps) {
  const { hubs, revision, run, busy } = props;
  const active = hubs.filter((h) => h.active);
  const templates = useResource<Template[]>("/simulations/templates");
  const history = useResource<JsonRecord[]>("/simulations", revision);
  const [kind, setKind] = useState("DEMAND_SURGE");
  const [target, setTarget] = useState(
    active.find((h) => h.id.includes("LIBRARY"))?.id ?? active[0]?.id ?? "",
  );
  const [parameters, setParameters] = useState<JsonRecord>({ demand_increase_percent: 120 });
  const [horizon, setHorizon] = useState(120);
  const [step, setStep] = useState(5);
  const [base, setBase] = useState<JsonRecord | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [bId, setBId] = useState<string | null>(null);
  const [metric, setMetric] = useState("unmet_demand");
  const makeIntervention = (): Intervention => ({
    source_hub_id: active.find((h) => h.id.includes("EAST"))?.id ?? active[0]?.id ?? "",
    target_hub_id: base?.input.target_hub_id ?? target,
    quantity: 1,
    apply_at_minute: 0,
  });
  const [interventions, setInterventions] = useState<Intervention[]>([]);
  const metadata = useResource<JsonRecord>(
    selectedId ? `/simulations/${selectedId}` : null,
    revision,
  );
  const results = useResource<JsonRecord>(
    selectedId && metadata.data?.status === "COMPLETED"
      ? `/simulations/${selectedId}/results`
      : null,
    revision,
  );
  const comparison = useResource<JsonRecord>(
    base && bId && bId !== base.id
      ? `/simulations/compare${query({ run_a: base.id, run_b: bId })}`
      : null,
    revision,
  );
  const [draftResult, setDraftResult] = useState<JsonRecord | null>(null);
  const startA = async () => {
    const value = await run(
      () =>
        api<JsonRecord>("/simulations", "POST", {
          scenario_type: kind,
          target_hub_id: target,
          horizon_minutes: horizon,
          step_minutes: step,
          parameters: { ...parameters, pre_transfers: [] },
        }),
      "Đã lưu lượt mô phỏng A.",
    );
    if (value) {
      setSelectedId(value.id);
      setBase(value.status === "COMPLETED" ? value : null);
      setBId(null);
      setDraftResult(null);
      setInterventions([]);
    }
  };
  const startB = async () => {
    if (!base) return;
    const value = await run(
      () =>
        api<JsonRecord>("/simulations", "POST", {
          ...base.input,
          snapshot_id: base.snapshot_id,
          parameters: { ...base.resolved_parameters, pre_transfers: interventions },
        }),
      "Đã lưu phương án B trên cùng snapshot với A.",
    );
    if (value) {
      setSelectedId(value.id);
      setBId(value.status === "COMPLETED" ? value.id : null);
      setDraftResult(null);
    }
  };
  const title = (id: string) => hubs.find((h) => h.id === id)?.name ?? id;
  const unit = (key: string, delta = false) =>
    key.includes("percent") ? (delta ? " điểm %" : "%") : key.includes("minutes") ? " phút" : "";
  const currentTemplate = templates.data?.find((t) => t.scenario_type === kind);
  const chartLines = results.data
    ? [
        {
          name: "Nền không có tác động",
          color: "#97a8a6",
          values: results.data.timeline
            .filter((f: JsonRecord) => f.baseline[metric] !== null)
            .map((f: JsonRecord) => [f.minute, f.baseline[metric]] as [number, number]),
        },
        {
          name: "Có tác động kịch bản",
          color: "#087e6c",
          values: results.data.timeline
            .filter((f: JsonRecord) => f.scenario[metric] !== null)
            .map((f: JsonRecord) => [f.minute, f.scenario[metric]] as [number, number]),
        },
      ]
    : [];
  return (
    <>
      <PageTitle
        eyebrow="THỬ TRƯỚC KHI QUYẾT ĐỊNH"
        title="Phòng mô phỏng What-if"
        description="Đóng băng dữ liệu, thử một tình huống và so sánh phương án điều chuyển trên cùng đầu vào."
      />
      <div className="simulation-layout">
        <div className="stack">
          <Panel
            title="1. Thiết lập tình huống A"
            description="A chứa tác động của kịch bản, chưa có điều chuyển can thiệp."
          >
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                startA();
              }}
            >
              <Field label="Kịch bản">
                <select
                  value={kind}
                  onChange={(e) => {
                    setKind(e.target.value);
                    setParameters(
                      templates.data?.find((t) => t.scenario_type === e.target.value)
                        ?.default_parameters ?? {},
                    );
                  }}
                >
                  {templates.data?.map((t) => (
                    <option value={t.scenario_type} key={t.scenario_type}>
                      {t.title}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Hub chịu tác động">
                <select value={target} onChange={(e) => setTarget(e.target.value)}>
                  {active.map((h) => (
                    <option key={h.id} value={h.id}>
                      {h.name}
                    </option>
                  ))}
                </select>
              </Field>
              {Object.entries(currentTemplate?.default_parameters ?? {}).map(
                ([key, defaultValue]) =>
                  key === "source_hub_id" ? (
                    <Field key={key} label="Hub cung cấp xe tập trung">
                      <select
                        value={parameters[key] ?? defaultValue}
                        onChange={(e) => setParameters((p) => ({ ...p, [key]: e.target.value }))}
                      >
                        {active
                          .filter((h) => h.id !== target)
                          .map((h) => (
                            <option value={h.id} key={h.id}>
                              {h.name}
                            </option>
                          ))}
                      </select>
                    </Field>
                  ) : (
                    <Field key={key} label={parameterNames[key] ?? key}>
                      <input
                        type="number"
                        required
                        min="1"
                        step={key.includes("percent") ? "0.1" : "1"}
                        value={parameters[key] ?? defaultValue}
                        onChange={(e) =>
                          setParameters((p) => ({ ...p, [key]: Number(e.target.value) }))
                        }
                      />
                    </Field>
                  ),
              )}
              <div className="form-grid">
                <Field label="Thời gian mô phỏng (phút)">
                  <input
                    type="number"
                    min="1"
                    max="1440"
                    required
                    value={horizon}
                    onChange={(e) => setHorizon(Number(e.target.value))}
                  />
                </Field>
                <Field label="Bước xuất kết quả (phút)">
                  <input
                    type="number"
                    min="1"
                    max={horizon}
                    required
                    value={step}
                    onChange={(e) => setStep(Number(e.target.value))}
                  />
                </Field>
              </div>
              <Button type="submit" disabled={busy || templates.loading}>
                <Icon name="lab" />
                {busy ? "Đang mô phỏng…" : "Đóng băng dữ liệu & chạy A"}
              </Button>
            </form>
          </Panel>
          <Panel
            title="2. Thử phương án B"
            description="B dùng cấu hình và snapshot của A; chỉ thêm điều chuyển giả định."
          >
            {!base ? (
              <p className="muted">Chạy A hoặc chọn một lượt đã hoàn tất trong lịch sử làm A.</p>
            ) : (
              <div className="stack">
                <div className="snapshot-card">
                  <span className="eyebrow">CÙNG ĐẦU VÀO</span>
                  <strong>
                    {title(base.input.target_hub_id)} · {base.input.horizon_minutes} phút
                  </strong>
                  <span className="mono small">{base.snapshot_id}</span>
                  <span className="small muted">A: {base.id}</span>
                </div>
                {interventions.map((entry, index) => (
                  <fieldset className="intervention" key={index}>
                    <legend>Điều chuyển {index + 1}</legend>
                    <div className="form-grid">
                      <Field label="Từ">
                        <select
                          value={entry.source_hub_id}
                          onChange={(e) =>
                            setInterventions((items) =>
                              items.map((item, i) =>
                                i === index ? { ...item, source_hub_id: e.target.value } : item,
                              ),
                            )
                          }
                        >
                          {active.map((h) => (
                            <option key={h.id} value={h.id}>
                              {h.name}
                            </option>
                          ))}
                        </select>
                      </Field>
                      <Field label="Đến">
                        <select
                          value={entry.target_hub_id}
                          onChange={(e) =>
                            setInterventions((items) =>
                              items.map((item, i) =>
                                i === index ? { ...item, target_hub_id: e.target.value } : item,
                              ),
                            )
                          }
                        >
                          {active.map((h) => (
                            <option key={h.id} value={h.id}>
                              {h.name}
                            </option>
                          ))}
                        </select>
                      </Field>
                      <Field label="Số xe">
                        <input
                          type="number"
                          min="1"
                          value={entry.quantity}
                          onChange={(e) =>
                            setInterventions((items) =>
                              items.map((item, i) =>
                                i === index ? { ...item, quantity: Number(e.target.value) } : item,
                              ),
                            )
                          }
                        />
                      </Field>
                      <Field label="Áp dụng ở phút">
                        <input
                          type="number"
                          min="0"
                          max={base.input.horizon_minutes}
                          value={entry.apply_at_minute}
                          onChange={(e) =>
                            setInterventions((items) =>
                              items.map((item, i) =>
                                i === index
                                  ? { ...item, apply_at_minute: Number(e.target.value) }
                                  : item,
                              ),
                            )
                          }
                        />
                      </Field>
                    </div>
                    <Button
                      variant="ghost"
                      onClick={() =>
                        setInterventions((items) => items.filter((_, i) => i !== index))
                      }
                    >
                      Xóa điều chuyển
                    </Button>
                  </fieldset>
                ))}
                <Button
                  variant="secondary"
                  onClick={() => setInterventions((items) => [...items, makeIntervention()])}
                >
                  + Thêm điều chuyển giả định
                </Button>
                <Button
                  disabled={
                    busy ||
                    !interventions.length ||
                    interventions.some(
                      (t) =>
                        t.source_hub_id === t.target_hub_id ||
                        t.quantity < 1 ||
                        t.apply_at_minute < 0 ||
                        t.apply_at_minute > base.input.horizon_minutes,
                    )
                  }
                  onClick={startB}
                >
                  <Icon name="arrows" />
                  Chạy phương án B
                </Button>
                <p className="small muted">
                  Điều chuyển mô phỏng diễn ra tức thời tại phút đã chọn. Chưa thay đổi xe và chỗ đỗ
                  thật.
                </p>
              </div>
            )}
          </Panel>
        </div>
        <div className="stack">
          <Panel
            title="Lượt chạy đã lưu"
            action={<span className="count-pill">{history.data?.length ?? 0}</span>}
          >
            {history.loading ? (
              <Loading />
            ) : history.error ? (
              <ErrorState error={history.error} retry={history.reload} />
            ) : history.data?.length ? (
              <>
                <Field label="Xem kết quả">
                  <select
                    value={selectedId ?? ""}
                    onChange={(e) => {
                      setSelectedId(e.target.value || null);
                      setDraftResult(null);
                    }}
                  >
                    <option value="">Chọn lượt chạy</option>
                    {history.data.map((item) => (
                      <option value={item.id} key={item.id}>
                        {formatTime(item.created_at)} · {title(item.input.target_hub_id)} ·{" "}
                        {item.id.slice(-6)} · {item.status}
                      </option>
                    ))}
                  </select>
                </Field>
                <div className="actions">
                  <Button
                    variant="ghost"
                    disabled={
                      metadata.data?.status !== "COMPLETED" ||
                      busy ||
                      Boolean(metadata.data?.resolved_parameters.pre_transfers.length)
                    }
                    onClick={() => {
                      if (metadata.data) {
                        setBase(metadata.data);
                        setBId(null);
                        setInterventions([]);
                      }
                    }}
                  >
                    Dùng lượt này làm A
                  </Button>
                  {base &&
                    selectedId &&
                    selectedId !== base.id &&
                    metadata.data?.status === "COMPLETED" && (
                      <Button variant="ghost" onClick={() => setBId(selectedId)}>
                        So sánh lượt này với A
                      </Button>
                    )}
                </div>
              </>
            ) : (
              <Empty
                title="Chưa có lượt mô phỏng"
                description="Thiết lập một tình huống và chạy A để xem kết quả tại đây."
              />
            )}
          </Panel>
          {metadata.loading && selectedId ? (
            <Loading />
          ) : metadata.error ? (
            <ErrorState error={metadata.error} retry={metadata.reload} />
          ) : (
            metadata.data && (
              <Panel
                title="Kết quả lượt đang chọn"
                action={<Status value={metadata.data.status} />}
              >
                <div className="stack">
                  <div className="inline wrap">
                    <span className={`badge ${metadata.data.isolation_verified ? "good" : "bad"}`}>
                      {metadata.data.isolation_verified
                        ? "Đầu vào được bảo toàn"
                        : "Chưa xác nhận cách ly"}
                    </span>
                    <span
                      className={`badge ${metadata.data.source_hashes_match ? "good" : "warm"}`}
                    >
                      {metadata.data.source_hashes_match
                        ? "Dữ liệu live không đổi trong lượt chạy"
                        : "Dữ liệu live thay đổi trong lượt chạy"}
                    </span>
                  </div>
                  {metadata.data.error_message && (
                    <Notice tone="error">{metadata.data.error_message}</Notice>
                  )}
                  {results.loading ? (
                    <Loading />
                  ) : results.error ? (
                    <ErrorState error={results.error} retry={results.reload} />
                  ) : (
                    results.data && (
                      <>
                        <div className="kpi-grid three">
                          <Kpi
                            title="Nhu cầu chưa đáp ứng"
                            value={results.data.scenario.unmet_demand}
                            detail={`Nền: ${results.data.baseline.unmet_demand}`}
                            icon="bike"
                          />
                          <Kpi
                            title="Lượt trả bị từ chối"
                            value={results.data.scenario.rejected_returns}
                            detail={`Nền: ${results.data.baseline.rejected_returns}`}
                            icon="pin"
                          />
                          <Kpi
                            title="Lượt chờ sạc"
                            value={results.data.scenario.charging_queue_length}
                            detail={`Nền: ${results.data.baseline.charging_queue_length}`}
                            icon="bolt"
                          />
                        </div>
                        <Field label="Chỉ số trên biểu đồ">
                          <select value={metric} onChange={(e) => setMetric(e.target.value)}>
                            {Object.entries(metricNames)
                              .filter(
                                ([key]) =>
                                  ![
                                    "estimated_wait_minutes",
                                    "effective_utilization_percent",
                                    "peak_utilization_percent",
                                  ].includes(key),
                              )
                              .map(([key, text]) => (
                                <option value={key} key={key}>
                                  {text}
                                </option>
                              ))}
                          </select>
                        </Field>
                        <LineChart lines={chartLines} unit="lượt / xe" />
                        <div className="table-wrap">
                          <table>
                            <thead>
                              <tr>
                                <th>Chỉ số cuối kỳ</th>
                                <th>Nền</th>
                                <th>Có tác động</th>
                                <th>Chênh lệch</th>
                              </tr>
                            </thead>
                            <tbody>
                              {Object.entries(metricNames).map(([key, text]) => (
                                <tr key={key}>
                                  <td>{text}</td>
                                  <td>
                                    {number(results.data!.baseline[key], 1)}
                                    {unit(key)}
                                  </td>
                                  <td>
                                    {number(results.data!.scenario[key], 1)}
                                    {unit(key)}
                                  </td>
                                  <td>
                                    {number(results.data!.delta[key], 1)}
                                    {unit(key, true)}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                        {!!results.data.pre_transfer_outcomes.length && (
                          <>
                            <h3>Kết quả can thiệp giả định</h3>
                            {results.data.pre_transfer_outcomes.map(
                              (outcome: JsonRecord, index: number) => (
                                <Notice
                                  key={index}
                                  tone={outcome.status === "APPLIED" ? "success" : "warning"}
                                >
                                  {outcome.status === "APPLIED" ? "Đã áp dụng" : "Chưa áp dụng"}{" "}
                                  điều chuyển {index + 1}:{" "}
                                  {outcome.reason ??
                                    outcome.message ??
                                    "Xem dữ liệu chi tiết bên dưới."}
                                </Notice>
                              ),
                            )}
                          </>
                        )}
                        <h3>Gợi ý từ kết quả</h3>
                        {results.data.recommendations.map((rec: JsonRecord, i: number) => (
                          <div className="recommendation-note" key={i}>
                            <Icon name={rec.type === "USER_REDIRECT" ? "pin" : "arrows"} />
                            <p>{rec.explanation}</p>
                          </div>
                        ))}
                        <div className="actions">
                          <a
                            className="button secondary"
                            href={`/api/v1/simulations/${selectedId}/export`}
                            download
                          >
                            Tải kết quả JSON
                            <Icon name="file" size={17} />
                          </a>
                          {metadata.data.resolved_parameters.pre_transfers.length > 0 && (
                            <Button
                              disabled={
                                busy ||
                                !results.data.pre_transfer_outcomes.every(
                                  (o: JsonRecord) => o.status === "APPLIED",
                                )
                              }
                              onClick={async () => {
                                const value = await run(
                                  () =>
                                    api<JsonRecord>(
                                      `/simulations/${selectedId}/create-plan-drafts`,
                                      "POST",
                                    ),
                                  "Đã tạo hoặc lấy lại bản nháp để review.",
                                );
                                if (value) setDraftResult(value);
                              }}
                            >
                              Tạo bản nháp điều chuyển
                            </Button>
                          )}
                        </div>
                        {draftResult && (
                          <Notice tone="success">
                            {draftResult.plans.length} bản nháp sẵn sàng.{" "}
                            {draftResult.warnings.join(" ")}{" "}
                            <Button variant="ghost" onClick={() => props.go("plans")}>
                              Mở Điều chuyển xe
                              <Icon name="arrow" size={16} />
                            </Button>
                          </Notice>
                        )}
                        <details>
                          <summary>Giả định và giới hạn mô hình</summary>
                          <ul>
                            {results.data.assumptions.map((item: string) => (
                              <li key={item}>{item}</li>
                            ))}
                          </ul>
                        </details>
                        <JsonDetails
                          value={{
                            configuration: metadata.data,
                            hub_impacts: results.data.hub_impacts,
                            pre_transfer_outcomes: results.data.pre_transfer_outcomes,
                          }}
                        />
                      </>
                    )
                  )}
                </div>
              </Panel>
            )
          )}
          {comparison.loading ? (
            <Loading />
          ) : comparison.error ? (
            <ErrorState error={comparison.error} retry={comparison.reload} />
          ) : (
            comparison.data && (
              <Panel
                title="So sánh phương án A / B"
                action={
                  <span className={`badge ${comparison.data.fair_comparison ? "good" : "warm"}`}>
                    {comparison.data.fair_comparison
                      ? "Cùng snapshot & cấu hình nền"
                      : "Có khác biệt đầu vào"}
                  </span>
                }
              >
                <div className="stack">
                  {comparison.data.warnings.map((warning: string) => (
                    <Notice tone="warning" key={warning}>
                      {warning}
                    </Notice>
                  ))}
                  <LineChart
                    lines={[
                      {
                        name: "Phương án A",
                        color: "#97a8a6",
                        values: comparison.data.timeline_compare.map(
                          (frame: JsonRecord) =>
                            [frame.minute, frame.scenario_a?.[metric] ?? null] as [
                              number,
                              number | null,
                            ],
                        ),
                      },
                      {
                        name: "Phương án B",
                        color: "#087e6c",
                        values: comparison.data.timeline_compare.map(
                          (frame: JsonRecord) =>
                            [frame.minute, frame.scenario_b?.[metric] ?? null] as [
                              number,
                              number | null,
                            ],
                        ),
                      },
                    ]}
                    unit="lượt / xe"
                  />
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Chỉ số</th>
                          <th>A</th>
                          <th>B</th>
                          <th>B − A</th>
                          <th>Thay đổi tương đối</th>
                        </tr>
                      </thead>
                      <tbody>
                        {Object.entries(comparison.data.improvement_delta).map(([key, raw]) => {
                          const value = raw as JsonRecord;
                          return (
                            <tr key={key}>
                              <td>{metricNames[key] ?? key}</td>
                              <td>
                                {number(value.a, 1)}
                                {unit(key)}
                              </td>
                              <td>
                                {number(value.b, 1)}
                                {unit(key)}
                              </td>
                              <td
                                className={
                                  value.improved === true
                                    ? "success-text"
                                    : value.improved === false && value.absolute_delta
                                      ? "warning-text"
                                      : ""
                                }
                              >
                                {number(value.absolute_delta, 1)}
                                {unit(key, true)}
                              </td>
                              <td>
                                {number(value.percent_change, 1)}
                                {value.percent_change === null ? "" : "%"}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                  <p className="small muted">
                    Chênh lệch tỷ lệ sử dụng được tính bằng điểm phần trăm. A bằng 0 và B khác 0 thì
                    không tính thay đổi tương đối.
                  </p>
                  <JsonDetails value={comparison.data} title="Xem các mốc so sánh A / B" />
                </div>
              </Panel>
            )
          )}
        </div>
      </div>
    </>
  );
}
