import { useState } from "react";
import { api } from "../api/client.js";
import { formatMoney } from "../api/query.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { Card, DataTable, Field, Notice, Pager, StatusBadge } from "../components/ui.jsx";
import { useList } from "../hooks/useList.js";

const PAGE_SIZE = 10;
const today = () => new Date().toISOString().slice(0, 10);

export default function PaymentsPage() {
  const { isManagement } = useAuth();
  const [filters, setFilters] = useState({ status: "", overdue: "" });
  const [page, setPage] = useState(1);
  const charges = useList("/rent-charges/", { ...filters, page, page_size: PAGE_SIZE });
  const payments = useList("/payments/", { page_size: 5 });
  const [paying, setPaying] = useState(null);
  const [payment, setPayment] = useState({ amount: "", paid_on: today(), method: "bank_transfer", reference: "" });
  const [message, setMessage] = useState({ kind: "", text: "" });

  function updateFilter(key, value) {
    setFilters({ ...filters, [key]: value });
    setPage(1);
  }

  async function recordPayment(event) {
    event.preventDefault();
    try {
      await api.post("/payments/", { ...payment, charge: paying.id });
      setMessage({ kind: "success", text: "Payment recorded." });
      setPaying(null);
      setPayment({ amount: "", paid_on: today(), method: "bank_transfer", reference: "" });
      charges.reload();
      payments.reload();
    } catch (err) {
      setMessage({ kind: "error", text: err.message });
    }
  }

  const chargeColumns = [
    { key: "tenant_name", label: "Tenant" },
    { key: "unit_label", label: "Unit" },
    { key: "due_date", label: "Due" },
    { key: "amount", label: "Amount", render: (row) => formatMoney(row.amount) },
    { key: "paid_amount", label: "Paid", render: (row) => formatMoney(row.paid_amount) },
    { key: "outstanding", label: "Outstanding", render: (row) => formatMoney(row.outstanding) },
    {
      key: "status",
      label: "Status",
      render: (row) => <StatusBadge value={row.effective_status} label={row.effective_status === "overdue" ? "Overdue" : row.status} />,
    },
    {
      key: "actions",
      label: "",
      render: (row) =>
        isManagement && row.status !== "paid" ? (
          <button className="btn btn-primary btn-small" onClick={() => setPaying(row)}>
            Record payment
          </button>
        ) : null,
    },
  ];

  const paymentColumns = [
    { key: "paid_on", label: "Date" },
    { key: "tenant_name", label: "Tenant" },
    { key: "amount", label: "Amount", render: (row) => formatMoney(row.amount) },
    { key: "method_display", label: "Method" },
    { key: "reference", label: "Reference", render: (row) => row.reference || "—" },
  ];

  return (
    <>
      <h1>{isManagement ? "Rent & payments" : "My rent"}</h1>
      <Notice kind={message.kind || "error"}>{message.text}</Notice>
      <Notice>{charges.error}</Notice>
      <Card title="Rent schedule">
        <div className="filters">
          <Field label="Status">
            <select value={filters.status} onChange={(e) => updateFilter("status", e.target.value)}>
              <option value="">All</option>
              <option value="pending">Pending</option>
              <option value="partial">Partially paid</option>
              <option value="paid">Paid</option>
            </select>
          </Field>
          <Field label="Show">
            <select value={filters.overdue} onChange={(e) => updateFilter("overdue", e.target.value)}>
              <option value="">All charges</option>
              <option value="1">Overdue only</option>
            </select>
          </Field>
        </div>
        <DataTable columns={chargeColumns} rows={charges.rows} loading={charges.loading} emptyText="No rent charges." />
        <Pager page={page} pageSize={PAGE_SIZE} count={charges.count} onChange={setPage} />
      </Card>

      {isManagement && paying && (
        <Card
          title={`Record payment · ${paying.tenant_name} · due ${paying.due_date}`}
          actions={<button className="btn btn-ghost" onClick={() => setPaying(null)}>Cancel</button>}
        >
          <form className="form-grid" onSubmit={recordPayment}>
            <Field label={`Amount (outstanding ${formatMoney(paying.outstanding)})`}>
              <input type="number" min="0.01" step="0.01" max={paying.outstanding} required value={payment.amount} onChange={(e) => setPayment({ ...payment, amount: e.target.value })} />
            </Field>
            <Field label="Date paid">
              <input type="date" required value={payment.paid_on} onChange={(e) => setPayment({ ...payment, paid_on: e.target.value })} />
            </Field>
            <Field label="Method">
              <select value={payment.method} onChange={(e) => setPayment({ ...payment, method: e.target.value })}>
                <option value="bank_transfer">Bank transfer</option>
                <option value="cash">Cash</option>
                <option value="check">Check</option>
                <option value="card">Card (recorded manually)</option>
              </select>
            </Field>
            <Field label="Reference">
              <input value={payment.reference} onChange={(e) => setPayment({ ...payment, reference: e.target.value })} />
            </Field>
            <div>
              <button className="btn btn-primary">Save payment</button>
            </div>
          </form>
        </Card>
      )}

      <Card title="Recent payments">
        <DataTable columns={paymentColumns} rows={payments.rows} loading={payments.loading} emptyText="No payments recorded yet." />
      </Card>
    </>
  );
}
