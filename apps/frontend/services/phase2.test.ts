import { afterEach, describe, expect, it, vi } from "vitest";
import { catalogueService } from "./catalogue";
import { producerService } from "./producers";

const calls: Array<{ method: string; path: string; body?: unknown }> = [];

vi.mock("@/lib/api", () => ({
  api: {
    get: async (path: string) => { calls.push({ method: "GET", path }); return []; },
    post: async (path: string, body?: unknown) => { calls.push({ method: "POST", path, body }); return {}; },
    patch: async (path: string, body?: unknown) => { calls.push({ method: "PATCH", path, body }); return {}; },
    delete: async (path: string) => { calls.push({ method: "DELETE", path }); return {}; },
  },
}));

afterEach(() => { calls.length = 0; });

describe("Phase 2 catalogue service", () => {
  it("builds commodity search and category query strings", async () => {
    await catalogueService.commodities({ search: "mai ze", category_id: "cat-1" });
    expect(calls[0].path).toBe("/catalogue/commodities?search=mai+ze&category_id=cat-1");
  });

  it("calls the global catalogue endpoints", async () => {
    await catalogueService.categories();
    await catalogueService.units();
    await catalogueService.grades();
    await catalogueService.qualityAttributes();
    expect(calls.map((c) => c.path)).toEqual([
      "/catalogue/categories",
      "/catalogue/units",
      "/catalogue/grades",
      "/catalogue/quality-attributes",
    ]);
  });
});

describe("Phase 2 producer service", () => {
  it("creates producers under the organisation-scoped path with private-by-default payload pass-through", async () => {
    await producerService.create("org-1", {
      kind: "producer", display_name: "Farmer", contact_person: "", phone: "",
      email: "", region: "", district: "", address_line: "", is_public_profile: false, notes: "",
    });
    expect(calls[0].method).toBe("POST");
    expect(calls[0].path).toBe("/organisations/org-1/producers");
    expect((calls[0].body as { is_public_profile: boolean }).is_public_profile).toBe(false);
  });

  it("links commodities and creates production records under the organisation scope", async () => {
    await producerService.linkCommodity("org-1", "p-1", { commodity_id: "c-1", is_primary: true });
    await producerService.createLocation("org-1", "p-1", {
      name: "Field", region: "", district: "", latitude: null, longitude: null, size_hectares: null, notes: "",
    });
    await producerService.createProductionRecord("org-1", {
      producer_id: "p-1", commodity_id: "c-1", location_id: null, season: "2026/27",
      estimated_quantity: "10", unit_id: "u-1", planted_area_hectares: null,
      planting_date: null, expected_harvest_date: null, notes: "",
    });
    expect(calls.map((c) => c.path)).toEqual([
      "/organisations/org-1/producers/p-1/commodities",
      "/organisations/org-1/producers/p-1/locations",
      "/organisations/org-1/production-records",
    ]);
  });

  it("filters production records by producer", async () => {
    await producerService.productionRecords("org-1", "p-1");
    expect(calls[0].path).toBe("/organisations/org-1/production-records?producer_id=p-1");
  });
});
