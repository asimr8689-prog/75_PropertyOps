import { useEffect, useState } from "react";
import { api } from "../api/client.js";
import { formatMoney, labelize } from "../api/query.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { Card, Notice, StatusBadge } from "../components/ui.jsx";

function Stat({ label, value }) {
  return (
    <div className="stat">
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

function ManagementDashboard({ data }) {
  const { occupancy, leases, rent, maintenance } = data;
  return (
    <>
      <div className="grid-stats">
        <Stat label="Occupancy rate" value={`${occupancy.occupancy_rate}%`} />
        <Stat label="Occupied units" value={`${occupancy.occupied} / ${occupancy.total_units}`} />
        <Stat label="Active leases" value={leases.by_status.active} />
        <Stat label="Expiring in 60 days" value={leases.expiring_within_60_days} />
        <Stat label="Outstanding rent" value={formatMoney(rent.outstanding)} />
        <Stat label="Overdue charges" value={`${rent.overdue_count} (${formatMoney(rent.overdue_amount)})`} />
        <Stat label="Open urgent requests" value={maintenance.open_urgent} />
        <Stat label="Tenants" value={data.tenants} />
      </div>
      <div className="two-col">
        <Card title="Lease status">
          <ul className="stack">
            {Object.entries(leases.by_status).map(([status, count]) => (
              <li key={status} className="filters">
                <StatusBadge value={status} /> <span>{count}</span>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Maintenance by status">
          <ul className="stack">
            {Object.entries(maintenance.by_status).map(([status, count]) => (
              <li key={status} className="filters">
                <StatusBadge value={status} /> <span>{count}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </>
  );
}

function TenantDashboard({ data }) {
  return (
    <div className="grid-stats">
      <Stat label="My unit" value={data.lease ? data.lease.unit : "No active lease"} />
      <Stat label="Monthly rent" value={data.lease ? formatMoney(data.lease.monthly_rent) : "—"} />
      <Stat label="Balance due" value={formatMoney(data.balance)} />
      <Stat label="Overdue payments" value={data.overdue_count ?? 0} />
      <Stat label="Open maintenance requests" value={data.open_requests ?? 0} />
      {data.lease && <Stat label="Lease ends" value={data.lease.end_date} />}
    </div>
  );
}

export default function DashboardPage() {
  const { user, isManagement } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/dashboard/")
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  return (
    <>
      <h1>Welcome, {user?.first_name || user?.username}</h1>
      <p className="muted">
        {labelize(user?.role)} · {data?.as_of ? `Figures as of ${data.as_of}` : ""}
      </p>
      <Notice>{error}</Notice>
      {!data && !error && <p className="muted">Loading dashboard…</p>}
      {data && (isManagement ? <ManagementDashboard data={data} /> : <TenantDashboard data={data} />)}
    </>
  );
}
