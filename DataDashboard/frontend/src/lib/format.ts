export function formatNumber(value: number, unit: string) {
  if (unit === "USD") {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      maximumFractionDigits: 0,
    }).format(value);
  }

  if (unit === "score") {
    return value.toFixed(1);
  }

  return new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(value);
}

export function formatDate(value: string | Date) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

export function formatChange(value: number | null | undefined) {
  if (value === null || value === undefined) {
    return "—";
  }
  const prefix = value > 0 ? "+" : "";
  return `${prefix}${value.toFixed(1)}%`;
}

export const CATEGORY_LABELS: Record<string, string> = {
  revenue: "Revenue",
  customers: "Customers",
  engagement: "Engagement",
  support: "Support",
};
