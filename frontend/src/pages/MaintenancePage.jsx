import { useEffect, useState } from "react";
import { api } from "../api/client.js";
import { labelize } from "../api/query.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { Card, DataTable, Field, Notice, Pager, StatusBadge } from "../components/ui.jsx";
import { useList } from "../hooks/useList.js";

const PAGE_SIZE = 10;
const emptyRequest = { unit: "", title: "", description: "", priority: "medium" };
const NEXT_STATUSES = {
  open: ["in_progress", "closed"],
  assigned: ["in_progress", "open", "resolved"],
  in_progress: ["assigned", "resolved"],
  resolved: ["in_progress", "closed"],
  closed: [],
};

export default function MaintenancePage() {
  const { user, isManagement } = useAuth();
  const [filters, setFilters] = useState({ status: "", priority: "" });
  const [page, setPage] = useState(1);
  const { rows, count, loading, error, reload } = useList("/maintenance/", { ...filters, page, page_size: PAGE_SIZE });
  const { rows: units } = useList("/units/", { page_size: 100 });
  const [form, setForm] = useState(emptyRequest);
  const [selected, setSelected] = useState(null);
  const [statusChoice, setStatusChoice] = useState("");
  const [note, setNote] = useState("");
  const [message, setMessage] = useState({ kind: "", text: "" });

  // Keep the detail panel in sync with the latest data after each change.
  useEffect(() => {
    if (selected) {
      const fresh = rows.find((row) => row.id === selected.id);
      if (fresh) setSelected(fresh);
    }
  }, [rows]); // eslint-disable-line react-hooks/exhaustive-deps

  function updateFilter(key, value) {
    setFilters({ ...filters, [key]: value });
    setPage(1);
  }

  async function run(action, success) {
    try {
      await action();
      setMessage({ kind: "success", text: success });
      reload();
    } catch (err) {
      setMessage({ kind: "error", text: err.message });
    }
  }

  async function submitRequest(event) {
    event.preventDefault();
    await run(() => api.post("/maintenance/", form), "Maintenance request submitted.");
    setForm(emptyRequest);
  }

  async function submitStatus(event) {
    event.preventDefault();
    await run(
      () => api.post(`/maintenance/${selected.id}/update-status/`, { status: statusChoice, note }),
      "Status updated."
    );
    setStatusChoice("");
    setNote("");
  }

  async function submitNote(event) {
    event.preventDefault();
    await run(() => api.post(`/maintenance/${selected.id}/notes/`, { body: note }), "Note added.");
    setNote("");
  }

  const columns = [
    { key: "title", label: "Issue", render: (row) => <button className="link" onClick={() => setSelected(row)}>{row.title}</button> },
    { key: "unit_label", label: "Unit" },
    { key: "priority", label: "Priority", render: (row) => <StatusBadge value={row.priority} /> },
    { key: "status", label: "Status", render: (row) => <StatusBadge value={row.status} label={row.status_display} /> },
    { key: "assigned_to_name", label: "Assigned to", render: (row) => row.assigned_to_name || "—" },
    { key: "created_at", label: "Reported", render: (row) => new Date(row.created_at).toLocaleDateString() },
  ];

  const canManage = isManagement;
  const canAddNote = selected && (canManage || selected.reported_by_name);

  return (
    <>
      <h1>{isManagement ? "Maintenance requests" : "Report an issue"}</h1>
      <Notice kind={message.kind || "error"}>{message.text}</Notice>
      <Notice>{error}</Notice>

      <Card title={isManagement ? "All requests" : "My requests"}>
        <div className="filters">
          <Field label="Status">
            <select value={filters.status} onChange={(e) => updateFilter("status", e.target.value)}>
              <option value="">All</option>
              {Object.keys(NEXT_STATUSES).map((s) => (
                <option key={s} value={s}>
                  {labelize(s)}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Priority">
            <select value={filters.priority} onChange={(e) => updateFilter("priority", e.target.value)}>
              <option value="">All</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </Field>
        </div>
        <DataTable columns={columns} rows={rows} loading={loading} emptyText="No maintenance requests." />
        <Pager page={page} pageSize={PAGE_SIZE} count={count} onChange={setPage} />
      </Card>

      {selected && (
        <Card
          title={`#${selected.id} · ${selected.title}`}
          actions={<button className="btn btn-ghost" onClick={() => setSelected(null)}>Close</button>}
        >
          <p>
            <strong>{selected.unit_label}</strong> · Priority <StatusBadge value={selected.priority} /> · Status{" "}
            <StatusBadge value={selected.status} label={selected.status_display} />
          </p>
          <p className="muted">{selected.description}</p>

          <h3>Progress notes</h3>
          {selected.notes.length === 0 && <p className="muted">No notes yet.</p>}
          <ul className="stack">
            {selected.notes.map((n) => (
              <li key={n.id}>
                <strong>{n.author_name || "Staff"}</strong> <small className="muted">{new Date(n.created_at).toLocaleString()}</small>
                <div>{n.body}</div>
              </li>
            ))}
          </ul>

          {canManage && (
            <div className="filters">
              <Field label="Assignment">
                <button
                  className="btn btn-ghost"
                  disabled={selected.assigned_to_name === user?.username}
                  onClick={() => run(() => api.post(`/maintenance/${selected.id}/assign/`, { assigned_to: user.id }), "Assigned to you.")}
                >
                  Assign to me
                </button>
              </Field>
              <form className="filters" onSubmit={submitStatus}>
                <Field label="Move to">
                  <select required value={statusChoice} onChange={(e) => setStatusChoice(e.target.value)}>
                    <option value="">Choose…</option>
                    {(NEXT_STATUSES[selected.status] || []).map((s) => (
                      <option key={s} value={s}>
                        {labelize(s)}
                      </option>
                    ))}
                  </select>
                </Field>
                <button className="btn btn-primary" disabled={!statusChoice}>
                  Update status
                </button>
              </form>
            </div>
          )}

          {canAddNote && (
            <form className="stack" onSubmit={submitNote}>
              <Field label="Add a note">
                <textarea rows={2} required value={note} onChange={(e) => setNote(e.target.value)} />
              </Field>
              <div>
                <button className="btn btn-ghost">Add note</button>
              </div>
            </form>
          )}
        </Card>
      )}

      <Card title="Submit a new request">
        <form className="stack" onSubmit={submitRequest}>
          <div className="form-grid">
            <Field label="Unit">
              <select required value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })}>
                <option value="">Select…</option>
                {units.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.property_name} · {u.building_name} · {u.unit_number}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Title">
              <input required minLength={3} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            </Field>
            <Field label="Priority">
              <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </Field>
          </div>
          <Field label="Description">
            <textarea rows={3} required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </Field>
          <div>
            <button className="btn btn-primary">Submit request</button>
          </div>
        </form>
      </Card>
    </>
  );
}
