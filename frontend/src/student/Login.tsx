import { useState } from "react";
import { api, errorMessage } from "../shared/api";
import type { User } from "../shared/api";
import { Button, Field, Icon, Notice } from "../shared/ui";
import Brand from "../shared/Brand";

const demoAccounts = [
  { title: "Sinh viên", sub: "Thuê xe & sạc", email: "student@campus.demo" },
  { title: "Điều phối", sub: "Vận hành Hub", email: "operator@campus.demo" },
  { title: "Giám sát", sub: "Duyệt điều chuyển", email: "supervisor@campus.demo" },
];

export default function Login({
  done,
  initialError,
}: {
  done: (user: User) => void;
  initialError: string;
}) {
  const [register, setRegister] = useState(false);
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [name, setName] = useState("");
  const [studentNumber, setStudentNumber] = useState("");
  const [error, setError] = useState(initialError);
  const [busy, setBusy] = useState(false);

  const loginWith = async (id: string, pass: string) => {
    setError("");
    setBusy(true);
    try {
      const user = await api<User>("/auth/login", "POST", { identifier: id, password: pass });
      setPassword("");
      done(user);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const submit = async () => {
    setError("");
    if (register && password !== confirm) {
      setError("Hai lần nhập mật khẩu chưa khớp.");
      return;
    }
    if (!register) {
      await loginWith(identifier, password);
      return;
    }
    setBusy(true);
    try {
      await api("/auth/register", "POST", {
        email: identifier,
        student_number: studentNumber,
        name,
        password,
      });
      const user = await api<User>("/auth/login", "POST", { identifier, password });
      setPassword("");
      done(user);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login-page">
      <section className="login-story">
        <Brand />
        <div>
          <h1>Di chuyển xanh trong khuôn viên ĐHQG-HCM.</h1>
          <p>
            Đặt xe điện theo khung giờ, theo dõi điểm sạc theo thời gian thực và điều phối toàn
            mạng lưới Hub trên một nền tảng duy nhất.
          </p>
          <div className="login-metrics">
            <div className="login-metric">
              <strong>Đặt nhanh</strong>
              <span>Giữ xe tức thì, kiểm tra pin & lịch tự động</span>
            </div>
            <div className="login-metric">
              <strong>Sạc thông minh</strong>
              <span>Xếp hàng ưu tiên & tự động chuyển cổng lỗi</span>
            </div>
            <div className="login-metric">
              <strong>What-if</strong>
              <span>Mô phỏng quá tải & lập phương án điều chuyển</span>
            </div>
          </div>
        </div>
        <span className="small" style={{ color: "#94a3b8" }}>
          Smart E-Mobility Hub · ĐHQG-HCM
        </span>
      </section>

      <section className="login-form-section">
        <div className="login-form-card">
          <span className="mobile-brand">
            <Brand />
          </span>
          <h2>{register ? "Đăng ký tài khoản sinh viên" : "Đăng nhập"}</h2>
          <p className="muted small" style={{ marginBottom: 18 }}>
            {register
              ? "Tạo tài khoản mới để đặt xe và sạc trong khuôn viên."
              : "Chọn nhanh vai trò bên dưới hoặc nhập tài khoản của bạn."}
          </p>

          <div className="tabs">
            <button
              type="button"
              className={!register ? "active" : ""}
              onClick={() => {
                setRegister(false);
                setError("");
              }}
            >
              Đăng nhập
            </button>
            <button
              type="button"
              className={register ? "active" : ""}
              onClick={() => {
                setRegister(true);
                setError("");
              }}
            >
              Đăng ký
            </button>
          </div>

          <form
            className="stack"
            onSubmit={(event) => {
              event.preventDefault();
              submit();
            }}
          >
            {register && (
              <>
                <Field label="Họ và tên">
                  <input
                    autoComplete="name"
                    required
                    minLength={2}
                    maxLength={100}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Nguyễn Minh Anh"
                  />
                </Field>
                <Field label="Mã số sinh viên">
                  <input
                    autoComplete="off"
                    required
                    pattern="[0-9]{6,12}"
                    inputMode="numeric"
                    title="Từ 6 đến 12 chữ số"
                    value={studentNumber}
                    onChange={(e) => setStudentNumber(e.target.value)}
                    placeholder="2210001"
                  />
                </Field>
              </>
            )}
            <Field label={register ? "Email" : "Email hoặc MSSV"}>
              <input
                type={register ? "email" : "text"}
                autoComplete="username"
                required
                maxLength={160}
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="student@campus.demo"
              />
            </Field>
            <Field label="Mật khẩu" hint={register ? "Từ 8 đến 128 ký tự." : undefined}>
              <input
                type="password"
                autoComplete={register ? "new-password" : "current-password"}
                required
                minLength={register ? 8 : 1}
                maxLength={128}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Nhập mật khẩu"
              />
            </Field>
            {register && (
              <Field label="Nhập lại mật khẩu">
                <input
                  type="password"
                  autoComplete="new-password"
                  required
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                />
              </Field>
            )}
            {error && <Notice tone="error">{error}</Notice>}
            <Button type="submit" disabled={busy}>
              {busy ? "Đang xử lý…" : register ? "Tạo tài khoản & đăng nhập" : "Đăng nhập"}
              <Icon name="arrow" size={17} />
            </Button>
          </form>

          {!register && (
            <div style={{ marginTop: 22, paddingTop: 18, borderTop: "1px solid var(--line)" }}>
              <span className="small muted" style={{ fontWeight: 600 }}>
                Vào nhanh tài khoản demo (1 chạm)
              </span>
              <div className="demo-role-grid">
                {demoAccounts.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    disabled={busy}
                    className="demo-role-card"
                    onClick={() => loginWith(acc.email, "Campus@123")}
                  >
                    <strong>{acc.title}</strong>
                    <span>{acc.sub}</span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
