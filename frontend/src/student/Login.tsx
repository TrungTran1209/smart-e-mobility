import { useState } from "react";
import { api, errorMessage } from "../shared/api";
import type { User } from "../shared/api";
import { Button, Field, Icon, Notice } from "../shared/ui";
import Brand from "../shared/Brand";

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
  const submit = async () => {
    setError("");
    if (register && password !== confirm) {
      setError("Hai lần nhập mật khẩu chưa khớp.");
      return;
    }
    setBusy(true);
    try {
      if (register)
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
        <div className="login-copy">
          <span className="eyebrow">DI CHUYỂN XANH, KẾT NỐI GẦN</span>
          <h1>
            Khuôn viên của bạn.
            <br />
            Hành trình của bạn.
          </h1>
          <p>
            Đặt xe, tìm chỗ đỗ và sạc điện.
            <br />
            Một tài khoản cho mọi điểm đến trong trường.
          </p>
          <div className="login-bike">
            <Icon name="bike" size={220} />
            <span className="login-orbit">
              <Icon name="bolt" size={38} />
            </span>
          </div>
          <div className="login-features">
            <span>
              <Icon name="pin" />
              Hub gần bạn
            </span>
            <span>
              <Icon name="shield" />
              Giữ xe rõ ràng
            </span>
            <span>
              <Icon name="bolt" />
              Sạc thuận tiện
            </span>
          </div>
        </div>
        <p className="login-footnote">Campus Move · Đồ án Công nghệ phần mềm</p>
      </section>
      <section className="login-form-section">
        <div className="login-form-card">
          <span className="mobile-brand">
            <Brand />
          </span>
          <p className="eyebrow">CHÀO MỪNG ĐẾN CAMPUS MOVE</p>
          <h2>{register ? "Tạo tài khoản sinh viên" : "Đăng nhập để bắt đầu"}</h2>
          <p className="muted">
            {register
              ? "Tự đăng ký dành cho sinh viên trong bản demo."
              : "Tiếp tục chuyến đi và quản lý hoạt động của bạn."}
          </p>
          <div className="tabs">
            <button
              className={!register ? "active" : ""}
              onClick={() => {
                setRegister(false);
                setError("");
              }}
            >
              Đăng nhập
            </button>
            <button
              className={register ? "active" : ""}
              onClick={() => {
                setRegister(true);
                setError("");
              }}
            >
              Đăng ký sinh viên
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
            <Field label={register ? "Email" : "Email hoặc mã số sinh viên"}>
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
              <Icon name="arrow" size={18} />
            </Button>
          </form>
          {!register && (
            <div className="demo-accounts">
              <span className="eyebrow">TÀI KHOẢN DEMO CÓ SẴN</span>
              <div className="actions">
                {[
                  ["Sinh viên", "student"],
                  ["Điều phối", "operator"],
                  ["Giám sát", "supervisor"],
                ].map(([title, account]) => (
                  <button
                    key={account}
                    type="button"
                    onClick={() => {
                      setIdentifier(`${account}@campus.demo`);
                      setPassword("Campus@123");
                      setError("");
                    }}
                  >
                    {title}
                    <Icon name="arrow" size={14} />
                  </button>
                ))}
              </div>
              <p className="small muted">Chọn vai trò để điền thông tin mẫu rồi bấm Đăng nhập.</p>
            </div>
          )}
          <p className="login-privacy small muted">
            <Icon name="shield" size={15} />
            Phiên đăng nhập riêng cho từng tài khoản.
          </p>
        </div>
      </section>
    </div>
  );
}
