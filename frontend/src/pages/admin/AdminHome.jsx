import DashboardLayout from "../../layouts/DashboardLayout";
import { useAuth } from "../../context/AuthContext";

const ADMIN_NAV = [{ to: "/admin", label: "Overview" }];

export default function AdminHome() {
  const { user } = useAuth();

  return (
    <DashboardLayout navItems={ADMIN_NAV} title="Admin Portal">
      <div className="card">
        <h2>Welcome, {user?.first_name}</h2>
        <p className="muted-text">
          Authentication and role-based access control are active for the{" "}
          <strong>Admin</strong> role.
        </p>
        <p className="muted-text">
          Upcoming modules to be added in Phases 4–8: Employee &amp; Department
          Management, Annual Budgets, Company-Wide Expense History, Financial
          Analysis Dashboard (Recharts), and PDF/Excel Reports.
        </p>
      </div>
    </DashboardLayout>
  );
}
