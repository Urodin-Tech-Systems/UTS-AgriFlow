import { api } from "@/lib/api";
import type {
  AggregationBatch,
  AggregationBatchInput,
  CollectionRecord,
  CollectionRecordInput,
} from "@/lib/types";

const base = (orgId: string) => `/organisations/${orgId}/aggregation-batches`;

/** Typed wrappers over the Phase 3 aggregation endpoints (/api/v1/...). */
export const aggregationService = {
  list: (orgId: string, params?: { status?: string; search?: string }) => {
    const query = new URLSearchParams();
    if (params?.status) query.set("status", params.status);
    if (params?.search) query.set("search", params.search);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return api.get<AggregationBatch[]>(`${base(orgId)}${suffix}`);
  },
  create: (orgId: string, input: AggregationBatchInput) =>
    api.post<AggregationBatch>(base(orgId), input),
  get: (orgId: string, batchId: string) => api.get<AggregationBatch>(`${base(orgId)}/${batchId}`),
  transition: (orgId: string, batchId: string, status: string) =>
    api.post<AggregationBatch>(`${base(orgId)}/${batchId}/transitions`, { status }),
  collections: (orgId: string, batchId: string) =>
    api.get<CollectionRecord[]>(`${base(orgId)}/${batchId}/collections`),
  createCollection: (orgId: string, batchId: string, input: CollectionRecordInput) =>
    api.post<CollectionRecord>(`${base(orgId)}/${batchId}/collections`, input),
};
