import type { AnalyzeResult, Expense } from "@/lib/types";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "/backend";

async function readError(response: Response) {
  const text = await response.text();
  throw new Error(text || `Request failed (${response.status})`);
}

export async function fetchExpenses(): Promise<Expense[]> {
  const response = await fetch(`${API_BASE}/expenses`, { cache: "no-store" });
  if (!response.ok) await readError(response);
  return response.json();
}

export async function saveExpense(payload: Partial<Expense> & { merchant: string; amount: number; category: string; date: string }) {
  const response = await fetch(`${API_BASE}/expenses`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...payload, source: payload.source ?? "dashboard" }),
  });
  if (!response.ok) await readError(response);
  return response.json() as Promise<Expense>;
}

export async function deleteExpense(id: string) {
  const response = await fetch(`${API_BASE}/expenses/${id}`, { method: "DELETE" });
  if (!response.ok) await readError(response);
}

export async function analyzeImage(file: File): Promise<AnalyzeResult> {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(`${API_BASE}/analyze`, { method: "POST", body: form });
  if (!response.ok) await readError(response);
  return response.json();
}

export async function fetchSampleReceipt(): Promise<File> {
  const response = await fetch(`${API_BASE}/demo/receipt`, { cache: "no-store" });
  if (!response.ok) await readError(response);
  const blob = await response.blob();
  return new File([blob], "sample-receipt.png", { type: "image/png" });
}

export function receiptUrl(filename: string | null) {
  if (!filename) return null;
  return `${API_BASE}/storage/${filename}`;
}
