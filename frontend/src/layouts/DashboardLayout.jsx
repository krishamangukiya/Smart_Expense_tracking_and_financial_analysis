import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const ROLE_LABELS = {
  admin: "Admin",
  manager: "Department Manager",
  employee: "Employee",
};

export default function DashboardLayout({ navItems, title, children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <span className="brand-mark">SE</span>
          <div>
            <div className="brand-title">Smart Expense</div>
            <div className="brand-sub">Tracking &amp; Analysis</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end
              className={({ isActive }) =>
                `nav-link${isActive ? " active" : ""}`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-summary">
            <div className="user-name">
              {user?.first_name} {user?.last_name}
            </div>
            <div className="user-email">{user?.email}</div>
            <span className={`role-badge role-${user?.role}`}>
              {ROLE_LABELS[user?.role] || user?.role}
            </span>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-full"
            onClick={handleLogout}
          >
            Sign Out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div>
            <h1 className="page-title">{title}</h1>
            {user?.department_name && (
              <p className="topbar-meta">Department: {user.department_name}</p>
            )}
          </div>
        </header>

        <main className="content">{children}</main>
      </div>
    </div>
  );
}
