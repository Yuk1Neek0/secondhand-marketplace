// src/utils/format.ts
export function formatPrice(cents: number | null | undefined, currency = "USD") {
  if (typeof cents !== "number") return "—";
  const v = Math.max(0, cents) / 100;
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(v);
}
