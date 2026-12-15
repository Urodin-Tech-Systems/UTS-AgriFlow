import { api } from "@/lib/api";
import type { AuditEventItem, InvitationCreated, Membership, MyOrganisation, Organisation, PermissionCatalogue, Role } from "@/lib/types";

/** Typed wrappers over the PR-A organisation endpoints (/api/v1/...). */

export const organisationService = {
  mine: () => api.get<MyOrganisation[]>("/me/organisations"),
  switchTo: (organisationId: string) =>
    api.post<Organisation>("/me/switch-organisation", { organisation_id: organisationId }),
  create: (input: { name: string; organisation_type: string }) =>
    api.post<Organisation>("/organisations", input),
  get: (id: string) => api.get<Organisation>(`/organisations/${id}`),
  update: (id: string, input: { name?: string; organisation_type?: string }) =>
    api.patch<Organisation>(`/organisations/${id}`, input),
  members: (id: string) => api.get<Membership[]>(`/organisations/${id}/members`),
  roles: (id: string) => api.get<Role[]>(`/organisations/${id}/roles`),
  permissions: () => api.get<PermissionCatalogue>("/permissions"),
  audit: (id: string) => api.get<AuditEventItem[]>(`/organisations/${id}/audit`),
  invite: (id: string, input: { email: string; role_id?: string | null }) =>
    api.post<InvitationCreated>(`/organisations/${id}/invitations`, input),
  acceptInvitation: (token: string) =>
    api.post<Membership>("/invitations/accept", { token }),
  revokeMember: (orgId: string, membershipId: string) =>
    api.post<Membership>(`/organisations/${orgId}/members/${membershipId}/revoke`),
  assignRole: (orgId: string, membershipId: string, roleId: string) =>
    api.post<Membership>(`/organisations/${orgId}/members/${membershipId}/roles`, { role_id: roleId }),
};
