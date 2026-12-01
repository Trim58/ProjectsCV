export const CATEGORIES = [
  { id: "groceries", label: "Groceries", color: "#34d399" },
  { id: "dining", label: "Dining", color: "#fbbf24" },
  { id: "transport", label: "Transport", color: "#60a5fa" },
  { id: "shopping", label: "Shopping", color: "#c084fc" },
  { id: "health", label: "Health", color: "#f87171" },
  { id: "entertainment", label: "Entertainment", color: "#f472b6" },
  { id: "other", label: "Other", color: "#94a3b8" },
] as const;

export type CategoryId = (typeof CATEGORIES)[number]["id"];

export type Expense = {
  id: string;
  merchant: string;
  amount: number;
  currency: string;
  category: string;
  date: string;
  note: string;
  receipt_filename: string | null;
  ocr_text: string | null;
  source: string;
  created_at: string;
  updated_at: string;
};

export type AnalyzeResult = {
  receipt_filename: string;
  ocr: {
    lines: { text: string; confidence: number }[];
    full_text: string;
    merchant: string | null;
    amount: number | null;
    date: string | null;
    error: string | null;
  };
  vision: {
    model: string;
    top: { label: string; score: number }[];
    error: string | null;
  };
  category: {
    label: string;
    confidence: number;
    scores: Record<string, number>;
  };
  suggested: {
    merchant: string;
    amount: number | null;
    date: string;
    category: string;
    note: string;
  };
};

export function formatMoney(amount: number, currency = "USD") {
  return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(amount);
}

export function categoryColor(id: string) {
  return CATEGORIES.find((item) => item.id === id)?.color ?? "#94a3b8";
}
