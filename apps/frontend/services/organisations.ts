import { api } from "@/lib/api";
import type { AuditEventItem, InvitationCreated, Membership, MyOrganisation, Organisation, PermissionCatalogue, Role } from "@/lib/types";

export interface InvitationInfo { email: string; organisation: Organisation; expires_at: string }
export interface EmailDomain { id: string; domain: string; verified: boolean; verified_at: string | null; challenge_expires_at: string | null }
export interface DomainChallenge { id: string; domain: string; verified: boolean; record_type: "TXT"; record_name: string; record_value: string; expires_at: string }
export interface OrganisationInvitation { id: string; email: string; status: string; role_id: string | null; invited_by: string | null; expires_at: string; created_at: string }

export const organisationService = {
  mine: () => api.get<MyOrganisation[]>("/me/organisations"),
  switchTo: (organisationId: string) => api.post<Organisation>("/me/switch-organisation", { organisation_id: organisationId }),
  create: (input: { name: string; organisation_type: string }) => api.post<Organisation>("/organisations", input),
  get: (id: string) => api.get<Organisation>(`/organisations/${id}`),
  update: (id: string, input: { name?: string; organisation_type?: string }) => api.patch<Organisation>(`/organisations/${id}`, input),
  members: (id: string) => api.get<Membership[]>(`/organisations/${id}/members`),
  roles: (id: string) => api.get<Role[]>(`/organisations/${id}/roles`),
  permissions: () => api.get<PermissionCatalogue>("/permissions"),
  audit: (id: string) => api.get<AuditEventItem[]>(`/organisations/${id}/audit`),
  invite: (id: string, input: { email: string; role_id?: string | null }) => api.post<InvitationCreated>(`/organisations/${id}/invitations`, input),
  invitations: (id: string) => api.get<OrganisationInvitation[]>(`/organisations/${id}/invitations/list`),
  revokeInvitation: (orgId: string, invitationId: string) => api.post<{ id: string; status: string }>(`/organisations/${orgId}/invitations/${invitationId}/revoke`),
  inspectInvitation: (email: string, token: string) => api.post<InvitationInfo>("/invitations/inspect", { email, token }),
  acceptInvitation: (token: string) => api.post<Membership>("/invitations/accept", { token }),
  emailDomains: (id: string) => api.get<EmailDomain[]>(`/organisations/${id}/email-domains`),
  startDomainVerification: (id: string, domain: string) => api.post<DomainChallenge>(`/organisations/${id}/email-domains`, { domain }),
  verifyDomain: (orgId: string, domainId: string) => api.post<EmailDomain>(`/organisations/${orgId}/email-domains/${domainId}/verify`),
  revokeMember: (orgId: string, membershipId: string) => api.post<Membership>(`/organisations/${orgId}/members/${membershipId}/revoke`),
  assignRole: (orgId: string, membershipId: string, roleId: string) => api.post<Membership>(`/organisations/${orgId}/members/${membershipId}/roles`, { role_id: roleId }),
};
