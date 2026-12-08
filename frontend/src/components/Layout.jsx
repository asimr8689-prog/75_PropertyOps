import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import { labelize } from "../api/query.js";

const MANAGEMENT_LINKS = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/properties", label: "Properties" },
  { to: "/units", label: "Units" },
  { to: "/tenants", label: "Tenants" },
  { to: "/leases", label: "Leases" },
  { to: "/payments", label: "Rent & payments" },
  { to: "/maintenance", label: "Maintenance" },
  { to: "/inspections", label: "Inspections" },
];

const TENANT_LINKS = [
  { to: "/", label: "My home", end: true },
  { to: "/leases", label: "My lease" },
  { to: "/payments", label: "My rent" },
  { to: "/maintenance", label: "Report an issue" },
];

export default function Layout() {
  const { user, logout, isManagement } = useAuth();
  const navigate = useNavigate();
  const links = isManagement ? MANAGEMENT_LINKS : TENANT_LINKS;

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">PropertyOps</div>
        <nav>
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end} className="nav-link">
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="user-box">
          <div>{user?.first_name || user?.username}</div>
          <small className="muted">{labelize(user?.role)}</small>
          <button className="btn btn-ghost" onClick={handleLogout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
