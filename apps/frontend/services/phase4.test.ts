import { afterEach, describe, expect, it, vi } from "vitest";
import { warehousingService } from "./warehousing";

const calls: Array<{ method: string; path: string; body?: unknown }> = [];

vi.mock("@/lib/api", () => ({
  api: {
    get: async (path: string) => {
      calls.push({ method: "GET", path });
      return [];
    },
    post: async (path: string, body?: unknown) => {
      calls.push({ method: "POST", path, body });
      return {};
    },
    patch: async (path: string, body?: unknown) => {
      calls.push({ method: "PATCH", path, body });
      return {};
    },
  },
}));

afterEach(() => {
  calls.length = 0;
});

describe("Phase 4 warehousing service", () => {
  it("creates warehouses and locations under the organisation scope", async () => {
    await warehousingService.createWarehouse("org-1", { name: "Central" });
    await warehousingService.locations("org-1", "wh-1");
    await warehousingService.createLocation("org-1", "wh-1", { name: "Bay A1" });
    expect(calls.map((c) => `${c.method} ${c.path}`)).toEqual([
      "POST /organisations/org-1/warehouses",
      "GET /organisations/org-1/warehouses/wh-1/locations",
      "POST /organisations/org-1/warehouses/wh-1/locations",
    ]);
  });

  it("posts receipts, operations and reversals to scoped paths", async () => {
    await warehousingService.eligibleSources("org-1");
    await warehousingService.createReceipt("org-1", { location_id: "loc-1", quantity: "10" });
    await warehousingService.reverseReceipt("org-1", "r-1", "entered in error");
    await warehousingService.createTransfer("org-1", { lot_id: "lot-1" });
    await warehousingService.createIssue("org-1", { lot_id: "lot-1" });
    await warehousingService.createAdjustment("org-1", { lot_id: "lot-1", direction: "out" });
    await warehousingService.reverseAdjustment("org-1", "a-1", "wrong lot");
    expect(calls.map((c) => `${c.method} ${c.path}`)).toEqual([
      "GET /organisations/org-1/inventory/eligible-sources",
      "POST /organisations/org-1/stock-receipts",
      "POST /organisations/org-1/stock-receipts/r-1/reversals",
      "POST /organisations/org-1/stock-transfers",
      "POST /organisations/org-1/stock-issues",
      "POST /organisations/org-1/stock-adjustments",
      "POST /organisations/org-1/stock-adjustments/a-1/reversals",
    ]);
    expect(calls[2].body).toEqual({ reversal_reason: "entered in error" });
  });

  it("builds balance, movement and count paths", async () => {
    await warehousingService.balances("org-1", { commodity_id: "c-1" });
    await warehousingService.movements("org-1", { lot_id: "lot-1" });
    await warehousingService.createCount("org-1", { location_id: "loc-1" });
    await warehousingService.addCountLine("org-1", "ct-1", { lot_id: "lot-1", counted_quantity: "5" });
    await warehousingService.completeCount("org-1", "ct-1");
    await warehousingService.cancelCount("org-1", "ct-1", "count abandoned");
    expect(calls.map((c) => c.path)).toEqual([
      "/organisations/org-1/stock-balances?commodity_id=c-1",
      "/organisations/org-1/inventory-movements?lot_id=lot-1",
      "/organisations/org-1/stock-counts",
      "/organisations/org-1/stock-counts/ct-1/lines",
      "/organisations/org-1/stock-counts/ct-1/complete",
      "/organisations/org-1/stock-counts/ct-1/cancel",
    ]);
  });
});
