import { api } from "@/lib/api";
import type {
  DeliveryRecord,
  DeliveryRecordInput,
  ProcurementRequirement,
  ProcurementRequirementInput,
  RequirementLineInput,
  SourcingRecord,
  SourcingRecordInput,
} from "@/lib/types";

const base = (orgId: string) => `/organisations/${orgId}/procurement-requirements`;

/** Typed wrappers over the Phase 3 procurement endpoints (/api/v1/...). */
export const procurementService = {
  list: (orgId: string, params?: { status?: string; search?: string }) => {
    const query = new URLSearchParams();
    if (params?.status) query.set("status", params.status);
    if (params?.search) query.set("search", params.search);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return api.get<ProcurementRequirement[]>(`${base(orgId)}${suffix}`);
  },
  create: (orgId: string, input: ProcurementRequirementInput) =>
    api.post<ProcurementRequirement>(base(orgId), input),
  get: (orgId: string, requirementId: string) =>
    api.get<ProcurementRequirement>(`${base(orgId)}/${requirementId}`),
  transition: (orgId: string, requirementId: string, status: string) =>
    api.post<ProcurementRequirement>(`${base(orgId)}/${requirementId}/transitions`, { status }),
  addLine: (orgId: string, requirementId: string, input: RequirementLineInput) =>
    api.post<ProcurementRequirement>(`${base(orgId)}/${requirementId}/lines`, input),
  sourcing: (orgId: string, requirementId: string) =>
    api.get<SourcingRecord[]>(`${base(orgId)}/${requirementId}/sourcing-records`),
  createSourcing: (orgId: string, requirementId: string, input: SourcingRecordInput) =>
    api.post<SourcingRecord>(`${base(orgId)}/${requirementId}/sourcing-records`, input),
  updateSourcing: (orgId: string, recordId: string, input: Partial<SourcingRecordInput>) =>
    api.patch<SourcingRecord>(`/organisations/${orgId}/sourcing-records/${recordId}`, input),
  deliveries: (orgId: string, requirementId: string) =>
    api.get<DeliveryRecord[]>(`${base(orgId)}/${requirementId}/deliveries`),
  createDelivery: (orgId: string, requirementId: string, input: DeliveryRecordInput) =>
    api.post<DeliveryRecord>(`${base(orgId)}/${requirementId}/deliveries`, input),
  updateDelivery: (orgId: string, deliveryId: string, input: Partial<DeliveryRecordInput>) =>
    api.patch<DeliveryRecord>(`/organisations/${orgId}/delivery-records/${deliveryId}`, input),
};
