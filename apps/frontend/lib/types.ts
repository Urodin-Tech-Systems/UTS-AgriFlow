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

export interface FieldErrors {
  [field: string]: string[];
}
