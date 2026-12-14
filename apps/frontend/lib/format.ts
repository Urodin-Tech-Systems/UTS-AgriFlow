/** Small formatting helpers (Phase 0 smoke-test surface). */
export function formatQuantity(value: number, unit: string): string {
  return `${value.toLocaleString("en-GB")} ${unit}`;
}
