import { api } from "@/lib/api";
import type {
  EligibleSource,
  InventoryMovement,
  StockAdjustment,
  StockBalance,
  StockCount,
  StorageLocation,
  StockIssue,
  StockLot,
  StockReceipt,
  StockTransfer,
  Warehouse,
} from "@/lib/types";

const orgBase = (orgId: string) => `/organisations/${orgId}`;

/** Typed wrappers over the Phase 4 warehousing endpoints (/api/v1/...). */
export const warehousingService = {
  warehouses: (orgId: string, params?: { status?: string; search?: string }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set("status", params.status);
    if (params?.search) q.set("search", params.search);
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return api.get<Warehouse[]>(`${orgBase(orgId)}/warehouses${suffix}`);
  },
  createWarehouse: (orgId: string, input: Record<string, unknown>) =>
    api.post<Warehouse>(`${orgBase(orgId)}/warehouses`, input),
  updateWarehouse: (orgId: string, id: string, input: Record<string, unknown>) =>
    api.patch<Warehouse>(`${orgBase(orgId)}/warehouses/${id}`, input),
  locations: (orgId: string, warehouseId: string) =>
    api.get<StorageLocation[]>(`${orgBase(orgId)}/warehouses/${warehouseId}/locations`),
  createLocation: (orgId: string, warehouseId: string, input: Record<string, unknown>) =>
    api.post<StorageLocation>(`${orgBase(orgId)}/warehouses/${warehouseId}/locations`, input),
  updateLocation: (orgId: string, id: string, input: Record<string, unknown>) =>
    api.patch<StorageLocation>(`${orgBase(orgId)}/storage-locations/${id}`, input),
  eligibleSources: (orgId: string) =>
    api.get<EligibleSource[]>(`${orgBase(orgId)}/inventory/eligible-sources`),
  receipts: (orgId: string) => api.get<StockReceipt[]>(`${orgBase(orgId)}/stock-receipts`),
  createReceipt: (orgId: string, input: Record<string, unknown>) =>
    api.post<StockReceipt>(`${orgBase(orgId)}/stock-receipts`, input),
  reverseReceipt: (orgId: string, id: string, reason: string) =>
    api.post<StockReceipt>(`${orgBase(orgId)}/stock-receipts/${id}/reversals`, {
      reversal_reason: reason,
    }),
  balances: (orgId: string, params?: { commodity_id?: string; warehouse_id?: string; location_id?: string }) => {
    const q = new URLSearchParams();
    if (params?.commodity_id) q.set("commodity_id", params.commodity_id);
    if (params?.warehouse_id) q.set("warehouse_id", params.warehouse_id);
    if (params?.location_id) q.set("location_id", params.location_id);
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return api.get<StockBalance[]>(`${orgBase(orgId)}/stock-balances${suffix}`);
  },
  lots: (orgId: string) => api.get<StockLot[]>(`${orgBase(orgId)}/stock-lots`),
  getLot: (orgId: string, id: string) => api.get<StockLot>(`${orgBase(orgId)}/stock-lots/${id}`),
  transfers: (orgId: string) => api.get<StockTransfer[]>(`${orgBase(orgId)}/stock-transfers`),
  createTransfer: (orgId: string, input: Record<string, unknown>) =>
    api.post<StockTransfer>(`${orgBase(orgId)}/stock-transfers`, input),
  reverseTransfer: (orgId: string, id: string, reason: string) =>
    api.post<StockTransfer>(`${orgBase(orgId)}/stock-transfers/${id}/reversals`, {
      reversal_reason: reason,
    }),
  issues: (orgId: string) => api.get<StockIssue[]>(`${orgBase(orgId)}/stock-issues`),
  createIssue: (orgId: string, input: Record<string, unknown>) =>
    api.post<StockIssue>(`${orgBase(orgId)}/stock-issues`, input),
  reverseIssue: (orgId: string, id: string, reason: string) =>
    api.post<StockIssue>(`${orgBase(orgId)}/stock-issues/${id}/reversals`, {
      reversal_reason: reason,
    }),
  adjustments: (orgId: string) => api.get<StockAdjustment[]>(`${orgBase(orgId)}/stock-adjustments`),
  createAdjustment: (orgId: string, input: Record<string, unknown>) =>
    api.post<StockAdjustment>(`${orgBase(orgId)}/stock-adjustments`, input),
  reverseAdjustment: (orgId: string, id: string, reason: string) =>
    api.post<StockAdjustment>(`${orgBase(orgId)}/stock-adjustments/${id}/reversals`, {
      reversal_reason: reason,
    }),
  counts: (orgId: string) => api.get<StockCount[]>(`${orgBase(orgId)}/stock-counts`),
  createCount: (orgId: string, input: Record<string, unknown>) =>
    api.post<StockCount>(`${orgBase(orgId)}/stock-counts`, input),
  addCountLine: (orgId: string, countId: string, input: Record<string, unknown>) =>
    api.post<StockCount>(`${orgBase(orgId)}/stock-counts/${countId}/lines`, input),
  completeCount: (orgId: string, countId: string) =>
    api.post<StockCount>(`${orgBase(orgId)}/stock-counts/${countId}/complete`, {}),
  cancelCount: (orgId: string, countId: string, reason: string) =>
    api.post<StockCount>(`${orgBase(orgId)}/stock-counts/${countId}/cancel`, {
      cancellation_reason: reason,
    }),
  movements: (orgId: string, params?: { lot_id?: string; location_id?: string }) => {
    const q = new URLSearchParams();
    if (params?.lot_id) q.set("lot_id", params.lot_id);
    if (params?.location_id) q.set("location_id", params.location_id);
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return api.get<InventoryMovement[]>(`${orgBase(orgId)}/inventory-movements${suffix}`);
  },
};
