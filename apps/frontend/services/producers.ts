import { api } from "@/lib/api";
import type {
  Producer,
  ProducerCommodityLink,
  ProducerInput,
  ProductionLocation,
  ProductionLocationInput,
  ProductionRecord,
  ProductionRecordInput,
} from "@/lib/types";

/** Typed wrappers over the Phase 2 organisation-scoped producer endpoints. */
export const producerService = {
  list: (orgId: string, params?: { search?: string; kind?: string; status?: string }) => {
    const query = new URLSearchParams();
    if (params?.search) query.set("search", params.search);
    if (params?.kind) query.set("kind", params.kind);
    if (params?.status) query.set("status", params.status);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return api.get<Producer[]>(`/organisations/${orgId}/producers${suffix}`);
  },
  create: (orgId: string, input: ProducerInput) =>
    api.post<Producer>(`/organisations/${orgId}/producers`, input),
  get: (orgId: string, producerId: string) =>
    api.get<Producer>(`/organisations/${orgId}/producers/${producerId}`),
  archive: (orgId: string, producerId: string) =>
    api.delete<Producer>(`/organisations/${orgId}/producers/${producerId}`),
  linkCommodity: (
    orgId: string,
    producerId: string,
    input: { commodity_id: string; grade_id?: string | null; is_primary?: boolean },
  ) =>
    api.post<ProducerCommodityLink>(
      `/organisations/${orgId}/producers/${producerId}/commodities`,
      input,
    ),
  unlinkCommodity: (orgId: string, producerId: string, linkId: string) =>
    api.delete<void>(`/organisations/${orgId}/producers/${producerId}/commodities/${linkId}`),
  locations: (orgId: string, producerId: string) =>
    api.get<ProductionLocation[]>(`/organisations/${orgId}/producers/${producerId}/locations`),
  createLocation: (orgId: string, producerId: string, input: ProductionLocationInput) =>
    api.post<ProductionLocation>(
      `/organisations/${orgId}/producers/${producerId}/locations`,
      input,
    ),
  deleteLocation: (orgId: string, producerId: string, locationId: string) =>
    api.delete<void>(`/organisations/${orgId}/producers/${producerId}/locations/${locationId}`),
  productionRecords: (orgId: string, producerId?: string) => {
    const suffix = producerId ? `?producer_id=${encodeURIComponent(producerId)}` : "";
    return api.get<ProductionRecord[]>(`/organisations/${orgId}/production-records${suffix}`);
  },
  createProductionRecord: (orgId: string, input: ProductionRecordInput) =>
    api.post<ProductionRecord>(`/organisations/${orgId}/production-records`, input),
  archiveProductionRecord: (orgId: string, recordId: string) =>
    api.delete<ProductionRecord>(`/organisations/${orgId}/production-records/${recordId}`),
};
