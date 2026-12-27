import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { getHomePathForRole, useAuth } from "../../context/AuthContext";

const DEMO_EMAILS = [
  { label: "Admin", email: "admin@demo.example" },
  { label: "Engineering Manager", email: "manager.engineering@demo.example" },
  { label: "Employee", email: "christelle_wiza83@example.com" },
];

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to={getHomePathForRole(user.role)} replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const signedInUser = await login(email.trim(), password);
      navigate(getHomePathForRole(signedInUser.role), { replace: true });
    } catch (err) {
      setError(err.message || "Unable to sign in. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="login-header">
          <div className="brand-mark brand-mark-lg">SE</div>
          <h1>Smart Expense Tracking</h1>
          <p className="muted-text">
            Financial Analysis System — Sign in to continue
          </p>
        </div>

        <form onSubmit={handleSubmit} className="form-stack">
          <label className="form-field">
            <span>Email address</span>
            <input
              type="email"
              required
              autoComplete="username"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@company.example"
            />
          </label>

          <label className="form-field">
            <span>Password</span>
            <input
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
            />
          </label>

          {error && (
            <div className="alert alert-error" role="alert">
              {error}
            </div>
          )}

          <button
            type="submit"
            className="btn btn-primary btn-full"
            disabled={submitting}
          >
            {submitting ? "Signing in…" : "Sign In"}
          </button>
        </form>

        <div className="demo-box">
          <div className="demo-title">Fictional Demo Accounts</div>
          <p className="demo-note">
            Click an account to fill its email (enter your seeded demo password).
          </p>
          <div className="demo-buttons">
            {DEMO_EMAILS.map((acct) => (
              <button
                key={acct.email}
                type="button"
                className="btn btn-chip"
                onClick={() => setEmail(acct.email)}
              >
                {acct.label}
              </button>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}
