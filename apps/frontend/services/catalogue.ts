import { api } from "@/lib/api";
import type {
  Commodity,
  CommodityCategory,
  CommodityGrade,
  MeasurementUnit,
  QualityAttribute,
} from "@/lib/types";

/** Typed wrappers over the Phase 2 global catalogue endpoints (/api/v1/catalogue/...). */
export const catalogueService = {
  categories: () => api.get<CommodityCategory[]>("/catalogue/categories"),
  commodities: (params?: { search?: string; category_id?: string }) => {
    const query = new URLSearchParams();
    if (params?.search) query.set("search", params.search);
    if (params?.category_id) query.set("category_id", params.category_id);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return api.get<Commodity[]>(`/catalogue/commodities${suffix}`);
  },
  commodity: (id: string) => api.get<Commodity>(`/catalogue/commodities/${id}`),
  units: () => api.get<MeasurementUnit[]>("/catalogue/units"),
  grades: () => api.get<CommodityGrade[]>("/catalogue/grades"),
  qualityAttributes: () => api.get<QualityAttribute[]>("/catalogue/quality-attributes"),
};
