import { useState } from "react";
import { api } from "../api/client.js";
import { formatMoney } from "../api/query.js";
import { Card, DataTable, Field, Notice, Pager, StatusBadge } from "../components/ui.jsx";
import { useList } from "../hooks/useList.js";

const PAGE_SIZE = 10;
const emptyUnit = { building: "", unit_number: "", floor: 1, bedrooms: 1, bathrooms: "1.0", square_feet: 0, base_rent: "", status: "available" };

export default function UnitsPage() {
  const [filters, setFilters] = useState({ status: "", search: "" });
  const [page, setPage] = useState(1);
  const params = { ...filters, page, page_size: PAGE_SIZE };
  const { rows, count, loading, error, reload } = useList("/units/", params);
  const { rows: buildings } = useList("/buildings/", { page_size: 100 });
  const [form, setForm] = useState(emptyUnit);
  const [message, setMessage] = useState({ kind: "", text: "" });

  function updateFilter(key, value) {
    setFilters({ ...filters, [key]: value });
    setPage(1);
  }

  async function createUnit(event) {
    event.preventDefault();
    try {
      await api.post("/units/", { ...form, floor: Number(form.floor), bedrooms: Number(form.bedrooms), square_feet: Number(form.square_feet) });
      setForm(emptyUnit);
      setMessage({ kind: "success", text: "Unit added." });
      reload();
    } catch (err) {
      setMessage({ kind: "error", text: err.message });
    }
  }

  async function setStatus(unit, status) {
    try {
      await api.patch(`/units/${unit.id}/`, { status });
      reload();
    } catch (err) {
      setMessage({ kind: "error", text: err.message });
    }
  }

  const columns = [
    { key: "unit_number", label: "Unit" },
    { key: "property_name", label: "Property" },
    { key: "building_name", label: "Building" },
    { key: "floor", label: "Floor" },
    { key: "bedrooms", label: "Beds" },
    { key: "base_rent", label: "Base rent", render: (row) => formatMoney(row.base_rent) },
    { key: "status", label: "Status", render: (row) => <StatusBadge value={row.status} label={row.status_display} /> },
    {
      key: "actions",
      label: "",
      render: (row) =>
        row.status === "occupied" ? (
          <span className="muted">Set by lease</span>
        ) : (
          <div className="actions">
            <button className="btn btn-ghost btn-small" onClick={() => setStatus(row, row.status === "maintenance" ? "available" : "maintenance")}>
              {row.status === "maintenance" ? "Mark available" : "Mark maintenance"}
            </button>
          </div>
        ),
    },
  ];

  return (
    <>
      <h1>Units</h1>
      <Notice kind={message.kind || "error"}>{message.text}</Notice>
      <Notice>{error}</Notice>
      <Card title="Rental units">
        <div className="filters">
          <Field label="Search unit number">
            <input value={filters.search} onChange={(e) => updateFilter("search", e.target.value)} />
          </Field>
          <Field label="Status">
            <select value={filters.status} onChange={(e) => updateFilter("status", e.target.value)}>
              <option value="">All</option>
              <option value="available">Available</option>
              <option value="occupied">Occupied</option>
              <option value="maintenance">Under maintenance</option>
            </select>
          </Field>
        </div>
        <DataTable columns={columns} rows={rows} loading={loading} emptyText="No units match these filters." />
        <Pager page={page} pageSize={PAGE_SIZE} count={count} onChange={setPage} />
      </Card>
      <Card title="Add unit">
        <form className="stack" onSubmit={createUnit}>
          <div className="form-grid">
            <Field label="Building">
              <select required value={form.building} onChange={(e) => setForm({ ...form, building: e.target.value })}>
                <option value="">Select…</option>
                {buildings.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.property_name} · {b.name}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Unit number">
              <input required value={form.unit_number} onChange={(e) => setForm({ ...form, unit_number: e.target.value })} />
            </Field>
            <Field label="Floor">
              <input type="number" min="0" value={form.floor} onChange={(e) => setForm({ ...form, floor: e.target.value })} />
            </Field>
            <Field label="Bedrooms">
              <input type="number" min="0" value={form.bedrooms} onChange={(e) => setForm({ ...form, bedrooms: e.target.value })} />
            </Field>
            <Field label="Bathrooms">
              <input value={form.bathrooms} onChange={(e) => setForm({ ...form, bathrooms: e.target.value })} />
            </Field>
            <Field label="Square feet">
              <input type="number" min="0" value={form.square_feet} onChange={(e) => setForm({ ...form, square_feet: e.target.value })} />
            </Field>
            <Field label="Base rent (monthly)">
              <input required type="number" min="0.01" step="0.01" value={form.base_rent} onChange={(e) => setForm({ ...form, base_rent: e.target.value })} />
            </Field>
          </div>
          <button className="btn btn-primary">Save unit</button>
        </form>
      </Card>
    </>
  );
}
