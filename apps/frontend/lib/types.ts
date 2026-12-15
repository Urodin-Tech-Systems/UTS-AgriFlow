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
