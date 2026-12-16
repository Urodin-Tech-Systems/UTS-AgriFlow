/**
 * Typed API contract for the Phase 1 PR-A backend (/api/v1/).
 *
 * Response shapes are taken from the PR-A implementation (service-layer
 * dicts in identity/views.py and organizations/services.py). The OpenAPI
 * schema describes request bodies precisely; most response bodies are
 * generic objects there, so these types are the documented contract
 * surface and must be kept in sync with the backend implementation.
 */

export interface CurrentUser {
  id: string;
  email: string;
  full_name: string;
  email_verified: boolean;
  date_joined: string;
}

export type OrganisationStatus = "active" | "suspended" | "closed";

export interface Organisation {
  id: string;
  name: string;
  organisation_type: string;
  status: OrganisationStatus;
  created_at: string | null;
}

export type MembershipStatus = "active" | "suspended" | "removed";

export interface Membership {
  id: string;
  organisation_id: string;
  user_id: string;
  user_email: string;
  full_name: string;
  status: MembershipStatus;
  joined_at: string | null;
  roles: string[];
}

/** Organisation entry enriched for the current caller (GET /me/organisations). */
export interface MyOrganisation extends Organisation {
  membership_id: string;
  membership_status: MembershipStatus;
  roles: string[];
  is_active?: boolean;
}

export interface Role {
  id: string;
  name: string;
  system_key: string | null;
  is_system: boolean;
  permissions: string[];
}

export interface InvitationCreated {
  id: string;
  email: string;
  role_id: string | null;
  expires_at: string;
  status: string;
}

export interface AuditEventItem {
  id: string;
  action: string;
  actor_id: string | null;
  target_type: string;
  target_id: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

/** Permission key -> human-readable description (GET /permissions). */
export type PermissionCatalogue = Record<string, string>;

// --- Phase 2: global commodity catalogue ---

export interface CommodityCategory {
  id: string;
  name: string;
  slug: string;
  description: string;
  sort_order: number;
  is_active: boolean;
}

export interface Commodity {
  id: string;
  category_id: string;
  category_name: string | null;
  code: string;
  name: string;
  description: string;
  sort_order: number;
  is_active: boolean;
}

export interface MeasurementUnit {
  id: string;
  code: string;
  name: string;
  symbol: string;
  dimension: string;
  is_active: boolean;
}

export interface CommodityGrade {
  id: string;
  code: string;
  name: string;
  description: string;
  sort_order: number;
  is_active: boolean;
}

export interface QualityAttribute {
  id: string;
  code: string;
  name: string;
  unit: string;
  description: string;
  is_active: boolean;
}

// --- Phase 2: organisation-owned producers and production ---

export type ProducerKind = "producer" | "supplier" | "both";
export type ProducerStatus = "active" | "inactive" | "suspended" | "archived";

export interface ProducerCommodityLink {
  id: string;
  producer_id: string;
  commodity_id: string;
  commodity_name: string | null;
  commodity_code: string | null;
  grade_id: string | null;
  grade_name: string | null;
  is_primary: boolean;
}

export interface Producer {
  id: string;
  organisation_id: string;
  kind: ProducerKind;
  display_name: string;
  contact_person: string;
  phone: string;
  email: string;
  region: string;
  district: string;
  address_line: string;
  status: ProducerStatus;
  is_public_profile: boolean;
  notes: string;
  created_at: string | null;
  updated_at: string | null;
  commodities: ProducerCommodityLink[];
}

export interface ProductionLocation {
  id: string;
  organisation_id: string;
  producer_id: string;
  name: string;
  region: string;
  district: string;
  latitude: string | null;
  longitude: string | null;
  size_hectares: string | null;
  notes: string;
  created_at: string | null;
}

export interface ProductionRecord {
  id: string;
  organisation_id: string;
  producer_id: string;
  producer_name: string | null;
  commodity_id: string;
  commodity_name: string | null;
  location_id: string | null;
  location_name: string | null;
  season: string;
  estimated_quantity: string;
  unit_id: string;
  unit_code: string | null;
  planted_area_hectares: string | null;
  planting_date: string | null;
  expected_harvest_date: string | null;
  status: string;
  notes: string;
  created_at: string | null;
}

export interface ProducerInput {
  kind: ProducerKind;
  display_name: string;
  contact_person: string;
  phone: string;
  email: string;
  region: string;
  district: string;
  address_line: string;
  is_public_profile: boolean;
  notes: string;
}

export interface ProductionLocationInput {
  name: string;
  region: string;
  district: string;
  latitude: string | null;
  longitude: string | null;
  size_hectares: string | null;
  notes: string;
}

export interface ProductionRecordInput {
  producer_id: string;
  commodity_id: string;
  location_id: string | null;
  season: string;
  estimated_quantity: string;
  unit_id: string;
  planted_area_hectares: string | null;
  planting_date: string | null;
  expected_harvest_date: string | null;
  notes: string;
}

export interface FieldErrors {
  [field: string]: string[];
}

// --- Phase 3: procurement & aggregation ---

export interface RequirementLine {
  id: string;
  requirement_id: string;
  commodity_id: string;
  commodity_name: string | null;
  commodity_code: string | null;
  grade_id: string | null;
  grade_name: string | null;
  quantity_required: string;
  quantity_delivered: string;
  quantity_remaining: string;
  unit_id: string;
  unit_code: string | null;
}

export interface ProcurementRequirement {
  id: string;
  organisation_id: string;
  reference: string;
  title: string;
  description: string;
  required_by_date: string | null;
  delivery_location: string;
  delivery_district: string;
  target_price_per_unit: string | null;
  target_currency: string;
  status: string;
  notes: string;
  created_at: string | null;
  updated_at: string | null;
  lines: RequirementLine[];
}

export interface RequirementLineInput {
  commodity_id: string;
  grade_id?: string | null;
  quantity_required: string;
  unit_id: string;
}

export interface ProcurementRequirementInput {
  title: string;
  description?: string;
  required_by_date?: string | null;
  delivery_location?: string;
  delivery_district?: string;
  target_price_per_unit?: string | null;
  target_currency?: string;
  notes?: string;
  lines: RequirementLineInput[];
}

export interface SourcingRecord {
  id: string;
  organisation_id: string;
  requirement_id: string;
  requirement_line_id: string;
  producer_id: string;
  producer_name: string | null;
  production_location_id: string | null;
  production_location_name: string | null;
  quantity: string;
  unit_id: string;
  unit_code: string | null;
  grade_id: string | null;
  grade_name: string | null;
  sourced_date: string | null;
  status: string;
  notes: string;
  recorded_by_email: string | null;
  created_at: string | null;
}

export interface SourcingRecordInput {
  requirement_line_id: string;
  producer_id: string;
  production_location_id?: string | null;
  quantity: string;
  unit_id: string;
  grade_id?: string | null;
  sourced_date: string;
  status?: string;
  notes?: string;
}

export interface DeliveryRecord {
  id: string;
  organisation_id: string;
  requirement_id: string;
  requirement_line_id: string;
  aggregation_batch_id: string | null;
  aggregation_batch_reference: string | null;
  quantity: string;
  unit_id: string;
  unit_code: string | null;
  grade_id: string | null;
  grade_name: string | null;
  delivery_date: string | null;
  delivery_location: string;
  outcome: string;
  notes: string;
  recorded_by_email: string | null;
  created_at: string | null;
}

export interface DeliveryRecordInput {
  requirement_line_id: string;
  aggregation_batch_id?: string | null;
  quantity: string;
  unit_id: string;
  grade_id?: string | null;
  delivery_date: string;
  delivery_location?: string;
  outcome?: string;
  notes?: string;
}

export interface AggregationBatch {
  id: string;
  organisation_id: string;
  reference: string;
  title: string;
  description: string;
  commodity_id: string;
  commodity_name: string | null;
  commodity_code: string | null;
  unit_id: string;
  unit_code: string | null;
  grade_id: string | null;
  grade_name: string | null;
  target_quantity: string | null;
  quantity_collected: string;
  collection_location: string;
  planned_date: string | null;
  status: string;
  notes: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface AggregationBatchInput {
  title: string;
  description?: string;
  commodity_id: string;
  unit_id: string;
  grade_id?: string | null;
  target_quantity?: string | null;
  collection_location?: string;
  planned_date?: string | null;
  notes?: string;
}

export interface CollectionRecord {
  id: string;
  organisation_id: string;
  batch_id: string;
  producer_id: string;
  producer_name: string | null;
  production_location_id: string | null;
  production_location_name: string | null;
  commodity_id: string;
  commodity_name: string | null;
  quantity: string;
  unit_id: string;
  unit_code: string | null;
  grade_id: string | null;
  grade_name: string | null;
  collection_date: string | null;
  outcome: string;
  notes: string;
  recorded_by_email: string | null;
  created_at: string | null;
}

export interface CollectionRecordInput {
  producer_id: string;
  production_location_id?: string | null;
  commodity_id?: string | null;
  quantity: string;
  unit_id: string;
  grade_id?: string | null;
  collection_date: string;
  outcome?: string;
  notes?: string;
}

// --- Phase 4: warehouses and inventory ---

export interface Warehouse {
  id: string;
  organisation_id: string;
  code: string;
  name: string;
  address: string;
  status: string;
  notes: string;
  capacity_quantity: string | null;
  capacity_unit_id: string | null;
  capacity_unit_code: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface StorageLocation {
  id: string;
  organisation_id: string;
  warehouse_id: string;
  warehouse_code: string | null;
  warehouse_name: string | null;
  code: string;
  name: string;
  zone: string;
  status: string;
  notes: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface EligibleSource {
  source_type: string;
  source_id: string;
  source_collection_id: string | null;
  source_delivery_id: string | null;
  quantity: string;
  remaining_quantity: string;
  commodity_id: string | null;
  commodity_code: string | null;
  unit_id: string;
  unit_code: string | null;
  grade_id: string | null;
  date: string | null;
  batch_reference: string | null;
  producer_name: string | null;
}

export interface StockBalance {
  lot_id: string;
  location_id: string;
  location_code: string;
  warehouse_id: string;
  warehouse_code: string | null;
  commodity_id: string;
  commodity_code: string | null;
  commodity_name: string | null;
  grade_id: string | null;
  grade_name: string | null;
  unit_id: string;
  unit_code: string | null;
  aggregation_batch_id: string | null;
  aggregation_batch_reference: string | null;
  quantity_on_hand: string;
  available_quantity: string;
}

export interface InventoryMovement {
  id: string;
  organisation_id: string;
  lot_id: string;
  location_id: string;
  location_code: string | null;
  movement_type: string;
  quantity: string;
  receipt_id: string | null;
  transfer_id: string | null;
  issue_id: string | null;
  adjustment_id: string | null;
  count_line_id: string | null;
  reversal_of_id: string | null;
  reason: string;
  created_at: string | null;
}

export interface StockLot {
  id: string;
  organisation_id: string;
  commodity_id: string;
  commodity_name: string | null;
  commodity_code: string | null;
  grade_id: string | null;
  grade_name: string | null;
  unit_id: string;
  unit_code: string | null;
  aggregation_batch_id: string | null;
  aggregation_batch_reference: string | null;
  received_date: string | null;
  total_balance: string;
  provenance: Record<string, unknown>;
  movements?: InventoryMovement[];
}

export interface StockHeader {
  id: string;
  organisation_id: string;
  reference: string;
  lot_id: string | null;
  quantity: string;
  status: string;
  notes: string;
  created_at: string | null;
  reversal_reason: string;
  reversed_at: string | null;
  [key: string]: unknown;
}

export type StockReceipt = StockHeader;
export type StockTransfer = StockHeader;
export type StockIssue = StockHeader;
export type StockAdjustment = StockHeader;

export interface StockCountLine {
  id: string;
  lot_id: string;
  commodity_code: string | null;
  unit_code: string | null;
  system_quantity: string;
  counted_quantity: string | null;
  variance_quantity: string | null;
}

export interface StockCount {
  id: string;
  organisation_id: string;
  reference: string;
  warehouse_id: string;
  location_id: string;
  location_code: string | null;
  status: string;
  notes: string;
  lines: StockCountLine[];
  cancellation_reason: string;
  created_at: string | null;
  completed_at: string | null;
  cancelled_at: string | null;
}
