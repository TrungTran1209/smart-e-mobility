import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./shared/styles.css";

class ErrorBoundary extends React.Component<{ children: React.ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(error: Error) {
    console.error("Campus Move render error", error);
  }
  render() {
    return this.state.failed ? (
      <div className="fatal-error">
        <h1>Chưa hiển thị được trang này</h1>
        <p>Hãy tải lại trang để tiếp tục.</p>
        <button className="button primary" onClick={() => location.reload()}>
          Tải lại trang
        </button>
      </div>
    ) : (
      this.props.children
    );
  }
}
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </React.StrictMode>,
);
