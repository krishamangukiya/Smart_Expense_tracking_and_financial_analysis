import { useEffect, useState } from "react";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function App() {
  const [apiStatus, setApiStatus] = useState("checking");

  useEffect(() => {
    fetch(`${API_BASE_URL}/health`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => setApiStatus(`Connected (${data.status} — phase: ${data.phase})`))
      .catch(() => setApiStatus("Backend not running yet (start FastAPI on port 8000 to verify)"));
  }, []);

  return (
    <main className="page">
      <section className="card">
        <h1>Smart Expense Tracking and Financial Analysis System</h1>
        <p className="subtitle">Phase 1 setup skeleton — React.js + Vite frontend</p>
        <div className="status-box">
          <strong>Backend API status:</strong> {apiStatus}
        </div>
      </section>
    </main>
  );
}

export default App;
