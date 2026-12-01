import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useSQLiteContext } from "expo-sqlite";

import { deleteExpense as deleteRow, listExpenses, markSynced, upsertExpense } from "@/lib/db";
import { syncExpense } from "@/lib/api";
import { createId, todayIso, type Expense } from "@/lib/types";

type Draft = {
  merchant: string;
  amount: number;
  category: string;
  date?: string;
  note?: string;
  receipt_uri?: string | null;
  ocr_text?: string | null;
};

type ExpensesContextValue = {
  expenses: Expense[];
  loading: boolean;
  refresh: () => Promise<void>;
  save: (draft: Draft, existingId?: string) => Promise<Expense>;
  remove: (id: string) => Promise<void>;
  syncAll: () => Promise<{ ok: number; failed: number }>;
};

const ExpensesContext = createContext<ExpensesContextValue | null>(null);

export function ExpensesProvider({ children }: { children: ReactNode }) {
  const db = useSQLiteContext();
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    const rows = await listExpenses(db);
    setExpenses(rows);
    setLoading(false);
  }, [db]);

  useEffect(() => {
    refresh().catch(() => setLoading(false));
  }, [refresh]);

  const save = useCallback(
    async (draft: Draft, existingId?: string) => {
      const now = new Date().toISOString();
      const current = existingId ? expenses.find((item) => item.id === existingId) : undefined;
      const expense: Expense = {
        id: existingId ?? createId(),
        merchant: draft.merchant.trim() || "Unknown merchant",
        amount: draft.amount,
        currency: "USD",
        category: draft.category,
        date: draft.date ?? todayIso(),
        note: draft.note ?? "",
        receipt_uri: draft.receipt_uri ?? current?.receipt_uri ?? null,
        ocr_text: draft.ocr_text ?? current?.ocr_text ?? null,
        synced: 0,
        created_at: current?.created_at ?? now,
        updated_at: now,
      };
      await upsertExpense(db, expense);
      await refresh();
      return expense;
    },
    [db, expenses, refresh],
  );

  const remove = useCallback(
    async (id: string) => {
      await deleteRow(db, id);
      await refresh();
    },
    [db, refresh],
  );

  const syncAll = useCallback(async () => {
    let ok = 0;
    let failed = 0;
    for (const expense of expenses) {
      try {
        await syncExpense(expense);
        await markSynced(db, expense.id);
        ok += 1;
      } catch {
        failed += 1;
      }
    }
    await refresh();
    return { ok, failed };
  }, [db, expenses, refresh]);

  const value = useMemo(
    () => ({ expenses, loading, refresh, save, remove, syncAll }),
    [expenses, loading, refresh, save, remove, syncAll],
  );

  return <ExpensesContext.Provider value={value}>{children}</ExpensesContext.Provider>;
}

export function useExpenses() {
  const value = useContext(ExpensesContext);
  if (!value) {
    throw new Error("useExpenses must be used inside ExpensesProvider");
  }
  return value;
}
