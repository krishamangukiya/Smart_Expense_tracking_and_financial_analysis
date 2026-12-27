import DashboardLayout from "../../layouts/DashboardLayout";
import { useAuth } from "../../context/AuthContext";

const EMPLOYEE_NAV = [{ to: "/employee", label: "Overview" }];

export default function EmployeeHome() {
  const { user } = useAuth();

  return (
    <DashboardLayout navItems={EMPLOYEE_NAV} title="Employee Portal">
      <div className="card">
        <h2>Welcome, {user?.first_name}</h2>
        <p className="muted-text">
          Authentication and role-based access control are active for the{" "}
          <strong>Employee</strong> role (department:{" "}
          <strong>{user?.department_name}</strong>).
        </p>
        <p className="muted-text">
          Upcoming modules to be added in Phases 5–7: Expense Submission with
          Receipt Upload, Personal Expense History, and ML Category Suggestion.
        </p>
      </div>
    </DashboardLayout>
  );
}
