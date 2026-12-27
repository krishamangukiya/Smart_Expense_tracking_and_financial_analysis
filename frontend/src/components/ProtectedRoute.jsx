import { Navigate } from "react-router-dom";
import { getHomePathForRole, useAuth } from "../context/AuthContext";

// Guards routes so unauthenticated users go to /login and users with another
// role are redirected to their own home page.
// NOTE: Real security is ALWAYS enforced by the FastAPI backend.
export default function ProtectedRoute({ allowedRoles, children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="center-screen">
        <p className="muted-text">Checking session…</p>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={getHomePathForRole(user.role)} replace />;
  }

  return children;
}
