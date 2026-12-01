export const CATEGORIES = [
  { id: "groceries", label: "Groceries", color: "#34d399", emoji: "🛒" },
  { id: "dining", label: "Dining", color: "#fbbf24", emoji: "🍽️" },
  { id: "transport", label: "Transport", color: "#60a5fa", emoji: "⛽" },
  { id: "shopping", label: "Shopping", color: "#c084fc", emoji: "🛍️" },
  { id: "health", label: "Health", color: "#f87171", emoji: "💊" },
  { id: "entertainment", label: "Entertainment", color: "#f472b6", emoji: "🎬" },
  { id: "other", label: "Other", color: "#94a3b8", emoji: "📦" },
] as const;

export type CategoryId = (typeof CATEGORIES)[number]["id"];

export function categoryMeta(id: string) {
  return CATEGORIES.find((item) => item.id === id) ?? CATEGORIES[CATEGORIES.length - 1];
}

export function formatMoney(amount: number, currency = "USD") {
  return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(amount);
}

export function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

export function monthKey(isoDate: string) {
  return isoDate.slice(0, 7);
}

export function createId() {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (char) => {
    const rand = (Math.random() * 16) | 0;
    const value = char === "x" ? rand : (rand & 0x3) | 0x8;
    return value.toString(16);
  });
}

export type Expense = {
  id: string;
  merchant: string;
  amount: number;
  currency: string;
  category: CategoryId | string;
  date: string;
  note: string;
  receipt_uri: string | null;
  ocr_text: string | null;
  synced: number;
  created_at: string;
  updated_at: string;
};
