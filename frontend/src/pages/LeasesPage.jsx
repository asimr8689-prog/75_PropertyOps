import { useState } from "react";
import { api } from "../api/client.js";
import { formatMoney } from "../api/query.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { Card, DataTable, Field, Notice, Pager, StatusBadge } from "../components/ui.jsx";
import { useList } from "../hooks/useList.js";

const PAGE_SIZE = 10;
const emptyLease = { tenant: "", unit: "", start_date: "", end_date: "", monthly_rent: "", deposit: "0" };

export default function LeasesPage() {
  const { isManagement } = useAuth();
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const { rows, count, loading, error, reload } = useList("/leases/", { status, page, page_size: PAGE_SIZE });
  const { rows: tenants } = useList("/tenants/", { page_size: 100 });
  const { rows: units } = useList("/units/", { page_size: 100 });
  const [form, setForm] = useState(emptyLease);
  const [renewing, setRenewing] = useState(null);
  const [renewal, setRenewal] = useState({ end_date: "", monthly_rent: "" });
  const [message, setMessage] = useState({ kind: "", text: "" });

  function report(kind, text) {
    setMessage({ kind, text });
  }

  async function run(action, success) {
    try {
      await action();
      report("success", success);
      reload();
    } catch (err) {
      report("error", err.message);
    }
  }

  function createDraft(event) {
    event.preventDefault();
    run(
      () => api.post("/leases/", { ...form, monthly_rent: form.monthly_rent, deposit: form.deposit }),
      "Draft lease created. Activate it to start the rent schedule."
    ).then(() => setForm(emptyLease));
  }

  function submitRenewal(event) {
    event.preventDefault();
    const payload = { end_date: renewal.end_date };
    if (renewal.monthly_rent) payload.monthly_rent = renewal.monthly_rent;
    run(() => api.post(`/leases/${renewing.id}/renew/`, payload), "Lease renewed. Rent schedule created.").then(() => {
      setRenewing(null);
      setRenewal({ end_date: "", monthly_rent: "" });
    });
  }

  const columns = [
    { key: "tenant_name", label: "Tenant" },
    { key: "unit_label", label: "Unit" },
    { key: "start_date", label: "Start" },
    { key: "end_date", label: "End" },
    { key: "monthly_rent", label: "Monthly rent", render: (row) => formatMoney(row.monthly_rent) },
    { key: "status", label: "Status", render: (row) => <StatusBadge value={row.status} label={row.status_display} /> },
    {
      key: "days_remaining",
      label: "Days left",
      render: (row) => (row.days_remaining === null ? "—" : row.days_remaining),
    },
    {
      key: "actions",
      label: "",
      render: (row) =>
        !isManagement ? null : (
          <div className="actions">
            {row.status === "draft" && (
              <>
                <button className="btn btn-primary btn-small" onClick={() => run(() => api.post(`/leases/${row.id}/activate/`), "Lease activated.")}>
                  Activate
                </button>
                <button className="btn btn-danger btn-small" onClick={() => run(() => api.remove(`/leases/${row.id}/`), "Draft deleted.")}>
                  Delete
                </button>
              </>
            )}
            {row.status === "active" && (
              <>
                <button className="btn btn-ghost btn-small" onClick={() => setRenewing(row)}>
                  Renew
                </button>
                <button className="btn btn-danger btn-small" onClick={() => run(() => api.post(`/leases/${row.id}/terminate/`), "Lease terminated.")}>
                  Terminate
                </button>
              </>
            )}
          </div>
        ),
    },
  ];

  return (
    <>
      <h1>{isManagement ? "Leases" : "My lease"}</h1>
      <Notice kind={message.kind || "error"}>{message.text}</Notice>
      <Notice>{error}</Notice>
      <Card
        title="Lease register"
        actions={
          <Field label="Status">
            <select
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All</option>
              <option value="draft">Draft</option>
              <option value="active">Active</option>
              <option value="expired">Expired</option>
              <option value="renewed">Renewed</option>
              <option value="terminated">Terminated</option>
            </select>
          </Field>
        }
      >
        <DataTable columns={columns} rows={rows} loading={loading} emptyText="No leases found." />
        <Pager page={page} pageSize={PAGE_SIZE} count={count} onChange={setPage} />
      </Card>

      {isManagement && renewing && (
        <Card title={`Renew lease for ${renewing.tenant_name}`} actions={<button className="btn btn-ghost" onClick={() => setRenewing(null)}>Cancel</button>}>
          <form className="form-grid" onSubmit={submitRenewal}>
            <Field label="New end date" hint="The renewal starts the day after the current lease ends.">
              <input type="date" required value={renewal.end_date} onChange={(e) => setRenewal({ ...renewal, end_date: e.target.value })} />
            </Field>
            <Field label="New monthly rent (optional)">
              <input type="number" min="0.01" step="0.01" value={renewal.monthly_rent} onChange={(e) => setRenewal({ ...renewal, monthly_rent: e.target.value })} />
            </Field>
            <div>
              <button className="btn btn-primary">Create renewal</button>
            </div>
          </form>
        </Card>
      )}

      {isManagement && (
        <Card title="New lease (draft)">
          <form className="stack" onSubmit={createDraft}>
            <div className="form-grid">
              <Field label="Tenant">
                <select required value={form.tenant} onChange={(e) => setForm({ ...form, tenant: e.target.value })}>
                  <option value="">Select…</option>
                  {tenants.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.full_name}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Unit">
                <select required value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })}>
                  <option value="">Select…</option>
                  {units
                    .filter((u) => u.status !== "maintenance")
                    .map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.property_name} · {u.building_name} · {u.unit_number}
                      </option>
                    ))}
                </select>
              </Field>
              <Field label="Start date">
                <input type="date" required value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
              </Field>
              <Field label="End date">
                <input type="date" required value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} />
              </Field>
              <Field label="Monthly rent">
                <input type="number" min="0.01" step="0.01" required value={form.monthly_rent} onChange={(e) => setForm({ ...form, monthly_rent: e.target.value })} />
              </Field>
              <Field label="Deposit">
                <input type="number" min="0" step="0.01" value={form.deposit} onChange={(e) => setForm({ ...form, deposit: e.target.value })} />
              </Field>
            </div>
            <button className="btn btn-primary">Create draft</button>
          </form>
        </Card>
      )}
    </>
  );
}
