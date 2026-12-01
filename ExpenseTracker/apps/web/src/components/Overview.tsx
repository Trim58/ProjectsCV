"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { fetchExpenses } from "@/lib/api";
import { CATEGORIES, categoryColor, formatMoney, type Expense } from "@/lib/types";

export function Overview() {
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchExpenses()
      .then((rows) => {
        setExpenses(rows);
        setError(null);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const total = expenses.reduce((sum, item) => sum + item.amount, 0);
  const thisMonth = expenses.filter((item) => item.date.slice(0, 7) === new Date().toISOString().slice(0, 7));
  const monthTotal = thisMonth.reduce((sum, item) => sum + item.amount, 0);

  const byCategory = useMemo(
    () =>
      CATEGORIES.map((category) => ({
        name: category.label,
        id: category.id,
        value: Number(
          expenses
            .filter((item) => item.category === category.id)
            .reduce((sum, item) => sum + item.amount, 0)
            .toFixed(2),
        ),
        color: category.color,
      })).filter((item) => item.value > 0),
    [expenses],
  );

  const byDay = useMemo(() => {
    const days: { date: string; amount: number }[] = [];
    for (let i = 13; i >= 0; i -= 1) {
      const date = new Date();
      date.setDate(date.getDate() - i);
      const key = [
        date.getFullYear(),
        String(date.getMonth() + 1).padStart(2, "0"),
        String(date.getDate()).padStart(2, "0"),
      ].join("-");
      days.push({
        date: key.slice(5),
        amount: Number(
          expenses
            .filter((item) => item.date === key)
            .reduce((sum, item) => sum + item.amount, 0)
            .toFixed(2),
        ),
      });
    }
    return days;
  }, [expenses]);

  if (loading) {
    return <p className="text-slate-400">Loading expenses…</p>;
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-amber-500/30 bg-amber-500/10 p-6 text-amber-100">
        <p className="font-semibold">Dashboard cannot reach the API</p>
        <p className="mt-2 text-sm text-amber-100/80">
          Start FastAPI on port 8000, then refresh. From <code>apps/api</code> run{" "}
          <code>.venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000</code>
        </p>
        <p className="mt-2 text-xs text-amber-200/70">{error}</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Spending overview</h1>
        <p className="mt-1 text-slate-400">Seeded demo data plus anything synced from the phone.</p>
      </div>

      <section className="grid gap-4 sm:grid-cols-3">
        <Stat label="All time" value={formatMoney(total)} hint={`${expenses.length} expenses`} />
        <Stat label="This month" value={formatMoney(monthTotal)} hint={`${thisMonth.length} ${thisMonth.length === 1 ? "receipt" : "receipts"}`} />
        <Stat
          label="Average"
          value={formatMoney(expenses.length ? total / expenses.length : 0)}
          hint="Per expense"
        />
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="mb-4 font-medium">By category</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={byCategory} dataKey="value" nameKey="name" innerRadius={58} outerRadius={90} paddingAngle={3}>
                  {byCategory.map((entry) => (
                    <Cell key={entry.id} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip formatter={(value) => formatMoney(Number(value))} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="mb-4 font-medium">Last 14 days</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={byDay}>
                <XAxis dataKey="date" stroke="#64748b" fontSize={12} />
                <YAxis stroke="#64748b" fontSize={12} />
                <Tooltip formatter={(value) => formatMoney(Number(value))} />
                <Bar dataKey="amount" fill="#2dd4bf" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      <section className="overflow-hidden rounded-2xl border border-slate-800">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-900 text-slate-400">
            <tr>
              <th className="px-4 py-3 font-medium">Merchant</th>
              <th className="px-4 py-3 font-medium">Category</th>
              <th className="px-4 py-3 font-medium">Date</th>
              <th className="px-4 py-3 font-medium text-right">Amount</th>
            </tr>
          </thead>
          <tbody>
            {expenses.map((expense) => (
              <tr key={expense.id} className="border-t border-slate-800">
                <td className="px-4 py-3 font-medium">{expense.merchant}</td>
                <td className="px-4 py-3">
                  <span
                    className="rounded-full px-2 py-1 text-xs font-semibold text-slate-950"
                    style={{ backgroundColor: categoryColor(expense.category) }}
                  >
                    {expense.category}
                  </span>
                </td>
                <td className="px-4 py-3 text-slate-400">{expense.date}</td>
                <td className="px-4 py-3 text-right font-semibold">{formatMoney(expense.amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}

function Stat({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
      <p className="text-xs uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
      <p className="text-sm text-slate-500">{hint}</p>
    </div>
  );
}
