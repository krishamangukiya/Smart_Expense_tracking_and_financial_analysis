import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import {
  AuthProvider,
  getHomePathForRole,
  useAuth,
} from "./context/AuthContext";
import AdminHome from "./pages/admin/AdminHome";
import LoginPage from "./pages/auth/LoginPage";
import EmployeeHome from "./pages/employee/EmployeeHome";
import ManagerHome from "./pages/manager/ManagerHome";

function RootRedirect() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="center-screen">
        <p className="muted-text">Loading…</p>
      </div>
    );
  }
  return <Navigate to={user ? getHomePathForRole(user.role) : "/login"} replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<RootRedirect />} />
          <Route path="/login" element={<LoginPage />} />

          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AdminHome />
              </ProtectedRoute>
            }
          />
          <Route
            path="/manager"
            element={
              <ProtectedRoute allowedRoles={["manager"]}>
                <ManagerHome />
              </ProtectedRoute>
            }
          />
          <Route
            path="/employee"
            element={
              <ProtectedRoute allowedRoles={["employee"]}>
                <EmployeeHome />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<RootRedirect />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
