import { useState } from "react";
import { api } from "../api/client.js";
import { Card, DataTable, Field, Notice, Pager, StatusBadge } from "../components/ui.jsx";
import { useList } from "../hooks/useList.js";

const PAGE_SIZE = 10;
const today = () => new Date().toISOString().slice(0, 10);
const emptyInspection = { unit: "", inspected_on: today(), overall_condition: "good", summary: "", notes: "" };

export default function InspectionsPage() {
  const [condition, setCondition] = useState("");
  const [page, setPage] = useState(1);
  const { rows, count, loading, error, reload } = useList("/inspections/", { condition, page, page_size: PAGE_SIZE });
  const { rows: units } = useList("/units/", { page_size: 100 });
  const [form, setForm] = useState(emptyInspection);
  const [message, setMessage] = useState({ kind: "", text: "" });

  async function createInspection(event) {
    event.preventDefault();
    try {
      await api.post("/inspections/", form);
      setForm(emptyInspection);
      setMessage({ kind: "success", text: "Inspection recorded." });
      reload();
    } catch (err) {
      setMessage({ kind: "error", text: err.message });
    }
  }

  const columns = [
    { key: "inspected_on", label: "Date" },
    { key: "unit_label", label: "Unit" },
    { key: "overall_condition", label: "Condition", render: (row) => <StatusBadge value={row.overall_condition} label={row.condition_display} /> },
    { key: "summary", label: "Summary" },
    { key: "notes", label: "Notes", render: (row) => row.notes || "—" },
    { key: "inspector_name", label: "Inspector", render: (row) => row.inspector_name || "—" },
  ];

  return (
    <>
      <h1>Inspections</h1>
      <Notice kind={message.kind || "error"}>{message.text}</Notice>
      <Notice>{error}</Notice>
      <Card
        title="Inspection records"
        actions={
          <Field label="Condition">
            <select
              value={condition}
              onChange={(e) => {
                setCondition(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All</option>
              <option value="good">Good</option>
              <option value="fair">Fair</option>
              <option value="poor">Poor</option>
            </select>
          </Field>
        }
      >
        <DataTable columns={columns} rows={rows} loading={loading} emptyText="No inspections recorded." />
        <Pager page={page} pageSize={PAGE_SIZE} count={count} onChange={setPage} />
      </Card>
      <Card title="Record an inspection">
        <form className="stack" onSubmit={createInspection}>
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
            <Field label="Date">
              <input type="date" required value={form.inspected_on} onChange={(e) => setForm({ ...form, inspected_on: e.target.value })} />
            </Field>
            <Field label="Overall condition">
              <select value={form.overall_condition} onChange={(e) => setForm({ ...form, overall_condition: e.target.value })}>
                <option value="good">Good</option>
                <option value="fair">Fair</option>
                <option value="poor">Poor</option>
              </select>
            </Field>
            <Field label="Summary">
              <input required minLength={3} value={form.summary} onChange={(e) => setForm({ ...form, summary: e.target.value })} />
            </Field>
          </div>
          <Field label="Notes">
            <textarea rows={3} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          </Field>
          <div>
            <button className="btn btn-primary">Save inspection</button>
          </div>
        </form>
      </Card>
    </>
  );
}
