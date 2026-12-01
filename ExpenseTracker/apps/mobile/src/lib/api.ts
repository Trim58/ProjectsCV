import Constants from "expo-constants";

import { type Expense } from "@/lib/types";

export function getApiBaseUrl() {
  const fromEnv = process.env.EXPO_PUBLIC_API_URL;
  if (fromEnv) return fromEnv.replace(/\/$/, "");

  const hostUri = Constants.expoConfig?.hostUri ?? Constants.linkingUri ?? "";
  const host = hostUri.replace(/^[a-z]+:\/\//, "").split("/")[0].split(":")[0];
  if (host && host !== "localhost" && host !== "127.0.0.1") {
    return `http://${host}:8000`;
  }
  return "http://127.0.0.1:8000";
}

export type AnalyzeResult = {
  receipt_filename: string;
  ocr: {
    full_text: string;
    merchant: string | null;
    amount: number | null;
    date: string | null;
    error: string | null;
  };
  vision: { model: string; top: { label: string; score: number }[]; error: string | null };
  category: { label: string; confidence: number; scores: Record<string, number> };
  suggested: {
    merchant: string;
    amount: number | null;
    date: string;
    category: string;
    note: string;
  };
};

export async function analyzeReceipt(uri: string): Promise<AnalyzeResult> {
  const form = new FormData();
  form.append("file", {
    uri,
    name: "receipt.jpg",
    type: "image/jpeg",
  } as unknown as Blob);

  const response = await fetch(`${getApiBaseUrl()}/analyze`, {
    method: "POST",
    body: form,
  });
  if (!response.ok) {
    throw new Error(`Analyze failed (${response.status})`);
  }
  return response.json();
}

export async function syncExpense(expense: Expense) {
  const response = await fetch(`${getApiBaseUrl()}/expenses`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      id: expense.id,
      merchant: expense.merchant,
      amount: expense.amount,
      currency: expense.currency,
      category: expense.category,
      date: expense.date,
      note: expense.note,
      ocr_text: expense.ocr_text,
      source: "mobile",
    }),
  });
  if (!response.ok) {
    throw new Error(`Sync failed (${response.status})`);
  }
}
