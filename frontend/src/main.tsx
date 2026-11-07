import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; error: Error | null }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error("Uncaught render error in React:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: "40px", fontFamily: "sans-serif", maxWidth: "800px", margin: "40px auto" }}>
          <div style={{ background: "#fef2f2", border: "1px solid #fecaca", borderRadius: "12px", padding: "24px" }}>
            <h2 style={{ color: "#b91c1c", margin: "0 0 12px" }}>⚠️ Đã xảy ra lỗi khi hiển thị giao diện</h2>
            <p style={{ color: "#7f1d1d", fontSize: "14px", lineHeight: "1.5" }}>
              {this.state.error?.message || "Lỗi không xác định trong quá trình render."}
            </p>
            {this.state.error?.stack && (
              <pre
                style={{
                  background: "#ffffff",
                  padding: "14px",
                  borderRadius: "8px",
                  border: "1px solid #fca5a5",
                  fontSize: "12px",
                  color: "#991b1b",
                  overflowX: "auto",
                  marginTop: "16px",
                  maxHeight: "300px",
                }}
              >
                {this.state.error.stack}
              </pre>
            )}
            <div style={{ marginTop: "20px", display: "flex", gap: "12px" }}>
              <button
                onClick={() => window.location.reload()}
                style={{
                  padding: "10px 18px",
                  background: "#059669",
                  color: "#fff",
                  border: "none",
                  borderRadius: "6px",
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                ↻ Tải lại trang
              </button>
              <button
                onClick={() => {
                  window.localStorage.clear();
                  window.location.reload();
                }}
                style={{
                  padding: "10px 18px",
                  background: "#fff",
                  color: "#475569",
                  border: "1px solid #cbd5e1",
                  borderRadius: "6px",
                  fontWeight: 500,
                  cursor: "pointer",
                }}
              >
                Xóa Cache &amp; Tải lại
              </button>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </React.StrictMode>,
);
