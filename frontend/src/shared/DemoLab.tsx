import { useState } from "react";
import { api, formatTime, number } from "./api";
import type { JsonRecord, Vehicle } from "./api";
import type { PageProps } from "./view";
import { useResource } from "./hooks";
import { Button, ErrorState, Field, Icon, JsonDetails, Loading, Modal, Notice, Panel } from "./ui";

export function DemoLab(props: PageProps & { close: () => void }) {
  const [result, setResult] = useState<JsonRecord | null>(null);
  const [minutes, setMinutes] = useState(15);
  const [vehicleId, setVehicleId] = useState("");
  const [confirmReset, setConfirmReset] = useState(false);
  const candidates = useResource<Vehicle[]>(
    "/mobility/hubs/HUB_METRO/vehicles?available_only=true",
    props.revision,
  );
  const selected = vehicleId || candidates.data?.[0]?.id || "";
  return (
    <Modal wide title="Demo Lab" close={props.close}>
      <div className="stack">
        <Notice>
          Thí nghiệm sử dụng dữ liệu demo đang lưu. Tăng giờ và thử tranh chấp sẽ thay đổi dữ liệu;
          reset có bước xác nhận riêng.
        </Notice>
        <div className="clock-display">
          <Icon name="clock" size={32} />
          <div>
            <span className="small muted">Giờ nghiệp vụ hiện tại</span>
            <strong>{formatTime(props.clock.current_time)}</strong>
            <span className="small muted">Đã tăng {number(props.clock.offset_minutes)} phút</span>
          </div>
        </div>
        <Panel
          title="Đi nhanh qua một mốc nghiệp vụ"
          description="Thử quá hạn nhận xe 15 phút, tăng ưu tiên sau 45 phút hoặc hoàn tất sạc."
        >
          <form
            className="inline-form"
            onSubmit={async (e) => {
              e.preventDefault();
              const value = await props.run(
                () => api<JsonRecord>("/demo/clock/advance", "POST", { minutes }),
                "Đã tăng giờ và xử lý các mốc phát sinh.",
              );
              if (value) setResult({ kind: "clock", ...value });
            }}
          >
            <Field label="Số phút tăng">
              <input
                type="number"
                min="1"
                max="1440"
                required
                value={minutes}
                onChange={(e) => setMinutes(Number(e.target.value))}
              />
            </Field>
            <Button disabled={props.busy} type="submit">
              Tăng giờ
              <Icon name="arrow" size={16} />
            </Button>
          </form>
          <div className="actions">
            {[15, 30, 45, 80].map((value) => (
              <Button variant="ghost" key={value} onClick={() => setMinutes(value)}>
                +{value} phút
              </Button>
            ))}
          </div>
        </Panel>
        <Panel
          title="Hai Student cùng giữ một xe"
          description="Hai yêu cầu dùng hai kết nối dữ liệu độc lập, bắt đầu tại cùng một hàng rào đồng bộ."
        >
          {candidates.loading ? (
            <Loading />
          ) : candidates.error ? (
            <ErrorState error={candidates.error} retry={candidates.reload} />
          ) : (
            <div className="inline-form">
              <Field label="Xe demo còn trống">
                <select value={selected} onChange={(e) => setVehicleId(e.target.value)}>
                  {candidates.data?.map((v) => (
                    <option value={v.id} key={v.id}>
                      {v.id} · phiên bản {v.version}
                    </option>
                  ))}
                </select>
              </Field>
              <Button
                disabled={props.busy || !selected}
                onClick={async () => {
                  const value = await props.run(() =>
                    api<JsonRecord>("/demo/concurrency-race", "POST", { vehicle_id: selected }),
                  );
                  if (value) setResult({ kind: "race", ...value });
                }}
              >
                Chạy thử tranh chấp
              </Button>
            </div>
          )}
          <p className="small muted">
            Hai Student mẫu cần chưa có đơn hoặc chuyến đang hoạt động. Có thể reset dữ liệu trước
            khi thử lại.
          </p>
        </Panel>
        {result && (
          <Panel title="Kết quả thí nghiệm">
            {result.kind === "race" ? (
              <>
                <Notice tone={result.invariant_passed ? "success" : "error"}>
                  {result.invariant_passed
                    ? "Đạt: đúng một người giữ được xe, một người nhận xung đột."
                    : "Chưa đạt điều kiện thí nghiệm; cần xem lại chi tiết."}
                </Notice>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Student</th>
                        <th>Kết quả HTTP</th>
                        <th>Thời gian</th>
                        <th>Thông báo</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.attempts.map((attempt: JsonRecord) => (
                        <tr key={attempt.student_id}>
                          <td>{attempt.student_id}</td>
                          <td>
                            <strong>{attempt.status_code}</strong>
                          </td>
                          <td>{number(attempt.latency_ms, 2)} ms</td>
                          <td>{attempt.message}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="small muted">
                  Phiên bản xe: {result.initial_version} → {result.final_vehicle.version}
                </p>
              </>
            ) : result.kind === "clock" ? (
              <>
                <p>Đã xử lý đến {formatTime(result.processed_until)}.</p>
                <div className="chips">
                  {Object.entries(result.summary).map(([key, value]) => (
                    <span key={key} className="chip">
                      {key}: {String(value)}
                    </span>
                  ))}
                </div>
                <ol className="timeline">
                  {result.events.slice(0, 30).map((event: JsonRecord, i: number) => (
                    <li key={i}>
                      <i />
                      <div>
                        <strong>{event.message}</strong>
                        <p className="small muted">
                          {formatTime(event.at)} · {event.entity_id}
                        </p>
                      </div>
                    </li>
                  ))}
                </ol>
                {result.events.length > 30 && (
                  <p className="small muted">
                    Hiển thị 30 sự kiện đầu; xem toàn bộ trong dữ liệu chi tiết.
                  </p>
                )}
              </>
            ) : (
              <Notice tone="success">
                Đã khôi phục dữ liệu mẫu. Tài khoản và nhật ký được giữ lại.
              </Notice>
            )}
            <JsonDetails value={result} />
          </Panel>
        )}
        <div className="reset-box">
          <div>
            <h3>Khôi phục dữ liệu demo</h3>
            <p className="small muted">
              Xóa đơn, chuyến, lượt sạc, sự cố, kế hoạch và mô phỏng; khởi tạo lại tài nguyên mẫu.
              Giữ tài khoản và audit.
            </p>
          </div>
          <Button variant="danger" disabled={props.busy} onClick={() => setConfirmReset(true)}>
            Reset dữ liệu
          </Button>
        </div>
        {confirmReset && (
          <div className="confirm-reset">
            <Notice tone="warning">
              Xác nhận bỏ các dữ liệu nghiệp vụ demo hiện tại và trở về bộ mẫu?
            </Notice>
            <div className="actions">
              <Button variant="secondary" onClick={() => setConfirmReset(false)}>
                Quay lại
              </Button>
              <Button
                variant="danger"
                disabled={props.busy}
                onClick={async () => {
                  const value = await props.run(
                    () => api<JsonRecord>("/demo/reset", "POST"),
                    "Đã khôi phục dữ liệu mẫu.",
                  );
                  if (value) {
                    setResult({ kind: "reset", ...value });
                    setConfirmReset(false);
                    setVehicleId("");
                  }
                }}
              >
                Xác nhận reset
              </Button>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
