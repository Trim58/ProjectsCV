import type { SQLiteDatabase } from "expo-sqlite";

import { type Expense } from "@/lib/types";

export async function migrateDb(db: SQLiteDatabase) {
  await db.execAsync(`
    PRAGMA journal_mode = WAL;
    CREATE TABLE IF NOT EXISTS expenses (
      id TEXT PRIMARY KEY NOT NULL,
      merchant TEXT NOT NULL,
      amount REAL NOT NULL,
      currency TEXT NOT NULL DEFAULT 'USD',
      category TEXT NOT NULL,
      date TEXT NOT NULL,
      note TEXT NOT NULL DEFAULT '',
      receipt_uri TEXT,
      ocr_text TEXT,
      synced INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
  `);
}

export async function listExpenses(db: SQLiteDatabase): Promise<Expense[]> {
  return db.getAllAsync<Expense>("SELECT * FROM expenses ORDER BY date DESC, created_at DESC");
}

export async function getExpense(db: SQLiteDatabase, id: string): Promise<Expense | null> {
  const row = await db.getFirstAsync<Expense>("SELECT * FROM expenses WHERE id = ?", id);
  return row ?? null;
}

export async function upsertExpense(db: SQLiteDatabase, expense: Expense) {
  await db.runAsync(
    `INSERT INTO expenses (
      id, merchant, amount, currency, category, date, note, receipt_uri, ocr_text, synced, created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(id) DO UPDATE SET
      merchant = excluded.merchant,
      amount = excluded.amount,
      currency = excluded.currency,
      category = excluded.category,
      date = excluded.date,
      note = excluded.note,
      receipt_uri = excluded.receipt_uri,
      ocr_text = excluded.ocr_text,
      synced = excluded.synced,
      updated_at = excluded.updated_at`,
    expense.id,
    expense.merchant,
    expense.amount,
    expense.currency,
    expense.category,
    expense.date,
    expense.note,
    expense.receipt_uri,
    expense.ocr_text,
    expense.synced,
    expense.created_at,
    expense.updated_at,
  );
}

export async function deleteExpense(db: SQLiteDatabase, id: string) {
  await db.runAsync("DELETE FROM expenses WHERE id = ?", id);
}

export async function markSynced(db: SQLiteDatabase, id: string) {
  await db.runAsync("UPDATE expenses SET synced = 1 WHERE id = ?", id);
}
