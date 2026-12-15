import { afterEach, describe, expect, it, vi } from "vitest";
import { aggregationService } from "./aggregation";
import { procurementService } from "./procurement";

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
    delete: async (path: string) => {
      calls.push({ method: "DELETE", path });
      return {};
    },
  },
}));

afterEach(() => {
  calls.length = 0;
});

describe("Phase 3 procurement service", () => {
  it("creates requirements under the organisation scope", async () => {
    await procurementService.create("org-1", {
      title: "Maize Q1",
      lines: [{ commodity_id: "c-1", quantity_required: "100", unit_id: "u-1" }],
    });
    expect(calls[0].method).toBe("POST");
    expect(calls[0].path).toBe("/organisations/org-1/procurement-requirements");
  });

  it("builds status filters and nested sourcing/delivery paths", async () => {
    await procurementService.list("org-1", { status: "open" });
    await procurementService.createSourcing("org-1", "r-1", {
      requirement_line_id: "l-1",
      producer_id: "p-1",
      quantity: "10",
      unit_id: "u-1",
      sourced_date: "2026-12-18",
    });
    await procurementService.createDelivery("org-1", "r-1", {
      requirement_line_id: "l-1",
      quantity: "10",
      unit_id: "u-1",
      delivery_date: "2026-12-20",
    });
    await procurementService.transition("org-1", "r-1", "open");
    expect(calls.map((c) => c.path)).toEqual([
      "/organisations/org-1/procurement-requirements?status=open",
      "/organisations/org-1/procurement-requirements/r-1/sourcing-records",
      "/organisations/org-1/procurement-requirements/r-1/deliveries",
      "/organisations/org-1/procurement-requirements/r-1/transitions",
    ]);
  });
});

describe("Phase 3 aggregation service", () => {
  it("creates batches and records collections under the organisation scope", async () => {
    await aggregationService.create("org-1", {
      title: "Batch",
      commodity_id: "c-1",
      unit_id: "u-1",
    });
    await aggregationService.createCollection("org-1", "b-1", {
      producer_id: "p-1",
      quantity: "25",
      unit_id: "u-1",
      collection_date: "2026-12-20",
    });
    expect(calls.map((c) => c.path)).toEqual([
      "/organisations/org-1/aggregation-batches",
      "/organisations/org-1/aggregation-batches/b-1/collections",
    ]);
  });
});
