import { useState } from "react";
import { api } from "../api/client.js";
import { Card, DataTable, Field, Notice, Pager } from "../components/ui.jsx";
import { useList } from "../hooks/useList.js";

const PAGE_SIZE = 10;
const emptyTenant = { full_name: "", email: "", phone: "", emergency_contact: "", username: "", password: "" };

export default function TenantsPage() {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const { rows, count, loading, error, reload } = useList("/tenants/", { search, page, page_size: PAGE_SIZE });
  const [form, setForm] = useState(emptyTenant);
  const [message, setMessage] = useState({ kind: "", text: "" });

  async function createTenant(event) {
    event.preventDefault();
    // Only send login fields when both are filled, so a tenant can be recorded without an account.
    const payload = { ...form };
    if (!payload.username || !payload.password) {
      delete payload.username;
      delete payload.password;
    }
    try {
      await api.post("/tenants/", payload);
      setForm(emptyTenant);
      setMessage({ kind: "success", text: "Tenant registered." });
      reload();
    } catch (err) {
      setMessage({ kind: "error", text: err.message });
    }
  }

  const columns = [
    { key: "full_name", label: "Name" },
    { key: "email", label: "Email" },
    { key: "phone", label: "Phone" },
    { key: "active_unit", label: "Current unit", render: (row) => row.active_unit || "Not assigned" },
    { key: "has_login", label: "Portal login", render: (row) => (row.has_login ? "Yes" : "No") },
  ];

  return (
    <>
      <h1>Tenants</h1>
      <Notice kind={message.kind || "error"}>{message.text}</Notice>
      <Notice>{error}</Notice>
      <Card
        title="Tenant directory"
        actions={
          <input
            placeholder="Search name or email"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        }
      >
        <DataTable columns={columns} rows={rows} loading={loading} emptyText="No tenants yet." />
        <Pager page={page} pageSize={PAGE_SIZE} count={count} onChange={setPage} />
      </Card>
      <Card title="Register tenant">
        <p className="muted">
          Assign a unit by creating a lease in the Leases page. Add a username and password to give the tenant portal access.
        </p>
        <form className="stack" onSubmit={createTenant}>
          <div className="form-grid">
            <Field label="Full name">
              <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
            </Field>
            <Field label="Email">
              <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </Field>
            <Field label="Phone">
              <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            </Field>
            <Field label="Emergency contact">
              <input value={form.emergency_contact} onChange={(e) => setForm({ ...form, emergency_contact: e.target.value })} />
            </Field>
            <Field label="Portal username (optional)">
              <input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} autoComplete="off" />
            </Field>
            <Field label="Portal password (optional)" hint="Minimum 8 characters">
              <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete="new-password" />
            </Field>
          </div>
          <button className="btn btn-primary">Register tenant</button>
        </form>
      </Card>
    </>
  );
}
