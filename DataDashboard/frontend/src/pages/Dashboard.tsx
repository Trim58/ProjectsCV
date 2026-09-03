import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import { CATEGORY_LABELS, formatChange, formatDate, formatNumber } from "../lib/format";

type Summary = {
  kpis: {
    key: string;
    label: string;
    value: number;
    unit: string;
    change: number | null;
    invert?: boolean;
  }[];
  revenueTrend: { date: string; value: number }[];
  customerTrend: { date: string; newCustomers: number; churned: number }[];
  recent: {
    id: string;
    name: string;
    category: string;
    value: number;
    unit: string;
    recordedAt: string;
  }[];
};

export function DashboardPage() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Summary>("/api/dashboard/summary")
      .then(setSummary)
      .catch(() => setError("Could not load dashboard"));
  }, []);

  if (error) {
    return <p className="text-rose">{error}</p>;
  }

  if (!summary) {
    return <p className="text-ink/60">Loading overview…</p>;
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="font-mono text-[11px] tracking-[0.22em] uppercase text-ink/45">Weekly pulse</p>
        <h2 className="text-3xl font-semibold tracking-tight">Company overview</h2>
      </header>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summary.kpis.map((kpi) => {
          const up = (kpi.change ?? 0) > 0;
          const good = kpi.invert ? !up : up;
          return (
            <article key={kpi.key} className="rounded-2xl border border-line bg-white/70 p-4">
              <p className="text-sm text-ink/55">{kpi.label}</p>
              <p className="mt-2 font-mono text-2xl">{formatNumber(kpi.value, kpi.unit)}</p>
              <p className={`mt-2 text-sm ${kpi.change === null ? "text-ink/45" : good ? "text-forest" : "text-rose"}`}>
                {formatChange(kpi.change)} vs last week
              </p>
            </article>
          );
        })}
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.4fr_0.8fr]">
        <article className="rounded-2xl border border-line bg-white/70 p-4">
          <h3 className="font-medium">Revenue trend</h3>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={summary.revenueTrend}>
                <CartesianGrid stroke="#e7dfd0" vertical={false} />
                <XAxis dataKey="date" tickFormatter={(value) => formatDate(value)} tick={{ fontSize: 12 }} />
                <YAxis tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`} tick={{ fontSize: 12 }} />
                <Tooltip
                  formatter={(value) => formatNumber(Number(value), "USD")}
                  labelFormatter={(label) => formatDate(String(label))}
                />
                <Line type="monotone" dataKey="value" stroke="#c45d26" strokeWidth={2.4} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </article>
        <article className="rounded-2xl border border-line bg-white/70 p-4">
          <h3 className="font-medium">New vs churned customers</h3>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.customerTrend}>
                <CartesianGrid stroke="#e7dfd0" vertical={false} />
                <XAxis dataKey="date" tickFormatter={(value) => formatDate(value)} tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip labelFormatter={(label) => formatDate(String(label))} />
                <Bar dataKey="newCustomers" name="New" fill="#2f6f4e" radius={[4, 4, 0, 0]} />
                <Bar dataKey="churned" name="Churned" fill="#9b3d3d" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
      </section>

      <section className="rounded-2xl border border-line bg-white/70 p-4">
        <h3 className="font-medium">Recent entries</h3>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-ink/50">
              <tr>
                <th className="py-2 font-medium">Metric</th>
                <th className="py-2 font-medium">Category</th>
                <th className="py-2 font-medium">Value</th>
                <th className="py-2 font-medium">Date</th>
              </tr>
            </thead>
            <tbody>
              {summary.recent.map((metric) => (
                <tr key={metric.id} className="border-t border-line">
                  <td className="py-2">{metric.name}</td>
                  <td className="py-2">{CATEGORY_LABELS[metric.category]}</td>
                  <td className="py-2 font-mono">{formatNumber(metric.value, metric.unit)}</td>
                  <td className="py-2">{formatDate(metric.recordedAt)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
