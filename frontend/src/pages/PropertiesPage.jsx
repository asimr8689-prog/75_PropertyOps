import { useState } from "react";
import { api } from "../api/client.js";
import { Card, DataTable, Field, Notice, Pager } from "../components/ui.jsx";
import { useList } from "../hooks/useList.js";

const PAGE_SIZE = 10;
const emptyProperty = { name: "", address_line: "", city: "", country: "", description: "" };
const emptyBuilding = { property: "", name: "", floors: 1 };

export default function PropertiesPage() {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const { rows, count, loading, error, reload } = useList("/properties/", { search, page, page_size: PAGE_SIZE });
  const { rows: propertyOptions } = useList("/properties/", { page_size: 100 });
  const [form, setForm] = useState(emptyProperty);
  const [building, setBuilding] = useState(emptyBuilding);
  const [message, setMessage] = useState({ kind: "", text: "" });

  async function createProperty(event) {
    event.preventDefault();
    try {
      await api.post("/properties/", form);
      setForm(emptyProperty);
      setMessage({ kind: "success", text: "Property created." });
      reload();
    } catch (err) {
      setMessage({ kind: "error", text: err.message });
    }
  }

  async function createBuilding(event) {
    event.preventDefault();
    try {
      await api.post("/buildings/", { ...building, floors: Number(building.floors) });
      setBuilding(emptyBuilding);
      setMessage({ kind: "success", text: "Building added." });
    } catch (err) {
      setMessage({ kind: "error", text: err.message });
    }
  }

  const columns = [
    { key: "name", label: "Name" },
    { key: "city", label: "City" },
    { key: "address_line", label: "Address" },
    { key: "building_count", label: "Buildings" },
    { key: "unit_count", label: "Units" },
    { key: "manager_name", label: "Manager", render: (row) => row.manager_name || "—" },
  ];

  return (
    <>
      <h1>Properties</h1>
      <Notice kind={message.kind || "error"}>{message.text}</Notice>
      <Notice>{error}</Notice>
      <Card
        title="All properties"
        actions={
          <input
            placeholder="Search name or city"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        }
      >
        <DataTable columns={columns} rows={rows} loading={loading} emptyText="No properties yet." />
        <Pager page={page} pageSize={PAGE_SIZE} count={count} onChange={setPage} />
      </Card>
      <div className="two-col">
        <Card title="Add property">
          <form className="stack" onSubmit={createProperty}>
            <div className="form-grid">
              <Field label="Name">
                <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </Field>
              <Field label="City">
                <input required value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
              </Field>
              <Field label="Address">
                <input required value={form.address_line} onChange={(e) => setForm({ ...form, address_line: e.target.value })} />
              </Field>
              <Field label="Country">
                <input value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })} />
              </Field>
            </div>
            <Field label="Description">
              <textarea rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
            </Field>
            <button className="btn btn-primary">Save property</button>
          </form>
        </Card>
        <Card title="Add building">
          <form className="stack" onSubmit={createBuilding}>
            <div className="form-grid">
              <Field label="Property">
                <select required value={building.property} onChange={(e) => setBuilding({ ...building, property: e.target.value })}>
                  <option value="">Select…</option>
                  {propertyOptions.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Building name">
                <input required value={building.name} onChange={(e) => setBuilding({ ...building, name: e.target.value })} />
              </Field>
              <Field label="Floors">
                <input type="number" min="1" value={building.floors} onChange={(e) => setBuilding({ ...building, floors: e.target.value })} />
              </Field>
            </div>
            <button className="btn btn-primary">Save building</button>
          </form>
        </Card>
      </div>
    </>
  );
}
