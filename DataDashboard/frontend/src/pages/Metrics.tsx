import { useEffect, useMemo, useState, type FormEvent } from "react";
import { api } from "../lib/api";
import { CATEGORY_LABELS, formatDate, formatNumber } from "../lib/format";

type Metric = {
  id: string;
  name: string;
  category: string;
  value: number;
  unit: string;
  recordedAt: string;
  notes: string | null;
  createdBy: { name: string };
};

const emptyForm = {
  name: "",
  category: "revenue",
  value: "",
  unit: "USD",
  recordedAt: new Date().toISOString().slice(0, 10),
  notes: "",
};

export function MetricsPage() {
  const [metrics, setMetrics] = useState<Metric[]>([]);
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function load() {
    const params = new URLSearchParams();
    if (category) params.set("category", category);
    if (search) params.set("search", search);
    const query = params.toString();
    const data = await api<{ metrics: Metric[] }>(`/api/metrics${query ? `?${query}` : ""}`);
    setMetrics(data.metrics);
  }

  useEffect(() => {
    load().catch(() => setError("Could not load metrics"));
  }, [category]);

  const title = useMemo(() => (editingId ? "Edit metric" : "Add metric"), [editingId]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    const payload = {
      name: form.name,
      category: form.category,
      value: Number(form.value),
      unit: form.unit,
      recordedAt: form.recordedAt,
      notes: form.notes || null,
    };

    try {
      if (editingId) {
        await api(`/api/metrics/${editingId}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await api("/api/metrics", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }
      setForm(emptyForm);
      setEditingId(null);
      await load();
    } catch {
      setError("Could not save metric. Check the fields and try again.");
    } finally {
      setSaving(false);
    }
  }

  async function onDelete(id: string) {
    if (!window.confirm("Delete this metric entry?")) {
      return;
    }
    await api(`/api/metrics/${id}`, { method: "DELETE" });
    await load();
  }

  function startEdit(metric: Metric) {
    setEditingId(metric.id);
    setForm({
      name: metric.name,
      category: metric.category,
      value: String(metric.value),
      unit: metric.unit,
      recordedAt: metric.recordedAt.slice(0, 10),
      notes: metric.notes ?? "",
    });
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] tracking-[0.22em] uppercase text-ink/45">CRUD</p>
          <h2 className="text-3xl font-semibold tracking-tight">Metric entries</h2>
        </div>
        <div className="flex flex-wrap gap-2">
          <input
            className="rounded-md border border-line bg-white px-3 py-2 text-sm"
            placeholder="Search name or notes"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                load().catch(() => setError("Could not load metrics"));
              }
            }}
          />
          <select
            className="rounded-md border border-line bg-white px-3 py-2 text-sm"
            value={category}
            onChange={(event) => setCategory(event.target.value)}
          >
            <option value="">All categories</option>
            {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="rounded-md bg-ink px-3 py-2 text-sm text-paper"
            onClick={() => load().catch(() => setError("Could not load metrics"))}
          >
            Filter
          </button>
        </div>
      </header>

      <div className="grid gap-6 xl:grid-cols-[1fr_320px]">
        <section className="rounded-2xl border border-line bg-white/70 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-ink/50">
              <tr>
                <th className="px-4 py-3 font-medium">Metric</th>
                <th className="px-4 py-3 font-medium">Category</th>
                <th className="px-4 py-3 font-medium">Value</th>
                <th className="px-4 py-3 font-medium">Date</th>
                <th className="px-4 py-3 font-medium">By</th>
                <th className="px-4 py-3 font-medium"></th>
              </tr>
            </thead>
            <tbody>
              {metrics.map((metric) => (
                <tr key={metric.id} className="border-t border-line">
                  <td className="px-4 py-3">
                    <div>{metric.name}</div>
                    {metric.notes ? <div className="text-xs text-ink/50">{metric.notes}</div> : null}
                  </td>
                  <td className="px-4 py-3">{CATEGORY_LABELS[metric.category]}</td>
                  <td className="px-4 py-3 font-mono">{formatNumber(metric.value, metric.unit)}</td>
                  <td className="px-4 py-3">{formatDate(metric.recordedAt)}</td>
                  <td className="px-4 py-3">{metric.createdBy.name}</td>
                  <td className="px-4 py-3 text-right whitespace-nowrap">
                    <button type="button" className="text-copper-dark" onClick={() => startEdit(metric)}>
                      Edit
                    </button>
                    <button type="button" className="ml-3 text-rose" onClick={() => onDelete(metric.id)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <form onSubmit={onSubmit} className="rounded-2xl border border-line bg-white/70 p-4 h-fit">
          <h3 className="font-medium">{title}</h3>
          <label className="mt-4 block text-sm">
            Name
            <input
              className="mt-1 w-full rounded-md border border-line px-3 py-2"
              value={form.name}
              onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
              required
            />
          </label>
          <label className="mt-3 block text-sm">
            Category
            <select
              className="mt-1 w-full rounded-md border border-line px-3 py-2"
              value={form.category}
              onChange={(event) => setForm((current) => ({ ...current, category: event.target.value }))}
            >
              {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <div className="mt-3 grid grid-cols-2 gap-2">
            <label className="block text-sm">
              Value
              <input
                className="mt-1 w-full rounded-md border border-line px-3 py-2"
                value={form.value}
                onChange={(event) => setForm((current) => ({ ...current, value: event.target.value }))}
                type="number"
                step="any"
                required
              />
            </label>
            <label className="block text-sm">
              Unit
              <input
                className="mt-1 w-full rounded-md border border-line px-3 py-2"
                value={form.unit}
                onChange={(event) => setForm((current) => ({ ...current, unit: event.target.value }))}
                required
              />
            </label>
          </div>
          <label className="mt-3 block text-sm">
            Date
            <input
              className="mt-1 w-full rounded-md border border-line px-3 py-2"
              value={form.recordedAt}
              onChange={(event) => setForm((current) => ({ ...current, recordedAt: event.target.value }))}
              type="date"
              required
            />
          </label>
          <label className="mt-3 block text-sm">
            Notes
            <textarea
              className="mt-1 w-full rounded-md border border-line px-3 py-2"
              value={form.notes}
              onChange={(event) => setForm((current) => ({ ...current, notes: event.target.value }))}
              rows={3}
            />
          </label>
          {error ? <p className="mt-3 text-sm text-rose">{error}</p> : null}
          <div className="mt-4 flex gap-2">
            <button type="submit" disabled={saving} className="rounded-md bg-ink px-3 py-2 text-sm text-paper">
              {saving ? "Saving…" : editingId ? "Save changes" : "Add entry"}
            </button>
            {editingId ? (
              <button
                type="button"
                className="rounded-md border border-line px-3 py-2 text-sm"
                onClick={() => {
                  setEditingId(null);
                  setForm(emptyForm);
                }}
              >
                Cancel
              </button>
            ) : null}
          </div>
        </form>
      </div>
    </div>
  );
}
