import DashboardLayout from "../../layouts/DashboardLayout";
import { useAuth } from "../../context/AuthContext";

const MANAGER_NAV = [{ to: "/manager", label: "Overview" }];

export default function ManagerHome() {
  const { user } = useAuth();

  return (
    <DashboardLayout navItems={MANAGER_NAV} title="Department Manager Portal">
      <div className="card">
        <h2>Welcome, {user?.first_name}</h2>
        <p className="muted-text">
          Authentication and role-based access control are active for the{" "}
          <strong>Department Manager</strong> role (assigned to{" "}
          <strong>{user?.department_name}</strong>).
        </p>
        <p className="muted-text">
          Upcoming modules to be added in Phases 5–8: Department Approval Queue
          (Approve / Reject with reason), Department Expense History, and
          Department Financial Summary.
        </p>
      </div>
    </DashboardLayout>
  );
}
