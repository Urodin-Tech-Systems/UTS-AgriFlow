"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useParams } from "next/navigation";
import { organisationService } from "@/services/organisations";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { LoadingState } from "@/components/ui/LoadingState";
import { ApiError } from "@/lib/api";
import type { Membership, Organisation, Role } from "@/lib/types";
import { OrganisationIdentitySettings } from "@/components/organisations/OrganisationIdentitySettings";

type Section<T> = { status: "loading" } | { status: "ok"; data: T } | { status: "error"; message: string };

const loading: Section<never> = { status: "loading" };

function messageOf(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.detail : fallback;
}

export default function OrganisationDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const [org, setOrg] = useState<Section<Organisation>>(loading);
  const [members, setMembers] = useState<Section<Membership[]>>(loading);
  const [roles, setRoles] = useState<Section<Role[]>>(loading);
  const [notice, setNotice] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [revokeBusyId, setRevokeBusyId] = useState<string | null>(null);
  const [assignBusy, setAssignBusy] = useState<Record<string, boolean>>({});
  const [selectedRole, setSelectedRole] = useState<Record<string, string>>({});

  const loadMembers = useCallback(async () => {
    try { setMembers({ status: "ok", data: await organisationService.members(id) }); }
    catch (err) { setMembers({ status: "error", message: messageOf(err, "Members could not be loaded.") }); }
  }, [id]);

  useEffect(() => {
    let active = true;
    organisationService.get(id)
      .then((data) => { if (active) setOrg({ status: "ok", data }); })
      .catch((err: unknown) => { if (active) setOrg({ status: "error", message: messageOf(err, "Organisation could not be loaded.") }); });
    organisationService.roles(id)
      .then((data) => { if (active) setRoles({ status: "ok", data }); })
      .catch((err: unknown) => { if (active) setRoles({ status: "error", message: messageOf(err, "Roles could not be loaded.") }); });
    void loadMembers();
    return () => { active = false; };
  }, [id, loadMembers]);

  async function onRevoke(membershipId: string) {
    setRevokeBusyId(membershipId); setActionError(null); setNotice(null);
    try { await organisationService.revokeMember(id, membershipId); setNotice("Membership revoked."); await loadMembers(); }
    catch (err) { setActionError(messageOf(err, "Membership could not be revoked.")); }
    finally { setRevokeBusyId(null); }
  }

  async function onAssign(event: FormEvent, membershipId: string) {
    event.preventDefault();
    const roleId = selectedRole[membershipId];
    if (!roleId) { setActionError("Choose a role to assign."); return; }
    setAssignBusy((s) => ({ ...s, [membershipId]: true })); setActionError(null); setNotice(null);
    try { await organisationService.assignRole(id, membershipId, roleId); setNotice("Role assigned."); await loadMembers(); }
    catch (err) { setActionError(messageOf(err, "Role could not be assigned.")); }
    finally { setAssignBusy((s) => ({ ...s, [membershipId]: false })); }
  }

  return (
    <div className="space-y-6">
      {org.status === "loading" ? <LoadingState label="Loading organisation..." /> : null}
      {org.status === "error" ? <Alert variant="error" title="Organisation unavailable">{org.message}</Alert> : null}
      {org.status === "ok" ? (
        <PageHeader eyebrow="Organisation" title={org.data.name}
          description={`${org.data.organisation_type || "Organisation"} · status ${org.data.status}`}
          actions={<Badge tone={org.data.status === "active" ? "success" : "warning"}>{org.data.status}</Badge>} />
      ) : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {actionError ? <Alert variant="error">{actionError}</Alert> : null}

      <Card className="p-5">
        <h2 className="font-semibold text-ink">Members</h2>
        <p className="mt-1 text-sm text-inksoft">Only members with the member-list permission can view this list; the backend enforces that check.</p>
        <div className="mt-4 space-y-3">
          {members.status === "loading" ? <LoadingState label="Loading members..." /> : null}
          {members.status === "error" ? <Alert variant="warning" title="Members unavailable">{members.message}</Alert> : null}
          {members.status === "ok" && members.data.length === 0 ? <p className="text-sm text-inksoft">No members listed.</p> : null}
          {members.status === "ok" ? members.data.map((member) => (
            <div key={member.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-line p-3">
              <div>
                <p className="text-sm font-medium text-ink">{member.full_name || member.user_email}</p>
                <p className="text-xs text-inksoft">{member.user_email} &middot; {member.status} &middot; roles: {member.roles.join(", ") || "none"}</p>
              </div>
              {roles.status === "ok" && member.status === "active" ? (
                <div className="flex flex-wrap items-center gap-2">
                  <form onSubmit={(e) => void onAssign(e, member.id)} className="flex items-center gap-2">
                    <label htmlFor={`role-${member.id}`} className="sr-only">Role for {member.user_email}</label>
                    <select id={`role-${member.id}`} value={selectedRole[member.id] ?? ""} onChange={(e) => setSelectedRole((s) => ({ ...s, [member.id]: e.target.value }))}
                      className="h-9 rounded-lg border border-line bg-surface px-2 text-sm text-ink focus:outline-none focus:ring-2 focus:ring-field/40">
                      <option value="">Select role</option>
                      {roles.data.map((role) => <option key={role.id} value={role.id}>{role.name}</option>)}
                    </select>
                    <Button type="submit" variant="secondary" size="sm" loading={Boolean(assignBusy[member.id])}>Assign</Button>
                  </form>
                  <Button variant="danger" size="sm" loading={revokeBusyId === member.id} onClick={() => void onRevoke(member.id)}>Revoke</Button>
                </div>
              ) : null}
            </div>
          )) : null}
        </div>
      </Card>

      <Card className="p-5">
        <h2 className="font-semibold text-ink">Roles and permissions</h2>
        <div className="mt-4 space-y-3">
          {roles.status === "loading" ? <LoadingState label="Loading roles..." /> : null}
          {roles.status === "error" ? <Alert variant="warning" title="Roles unavailable">{roles.message}</Alert> : null}
          {roles.status === "ok" && roles.data.length === 0 ? <p className="text-sm text-inksoft">No roles defined.</p> : null}
          {roles.status === "ok" ? roles.data.map((role) => (
            <div key={role.id} className="rounded-lg border border-line p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-medium text-ink">{role.name}</p>
                {role.is_system ? <Badge tone="forest">System role</Badge> : <Badge tone="neutral">Custom role</Badge>}
              </div>
              <p className="mt-1 text-xs text-inksoft">{role.permissions.length ? role.permissions.join(", ") : "No permissions assigned"}</p>
            </div>
          )) : null}
        </div>
      </Card>

      <OrganisationIdentitySettings organisationId={id} />
    </div>
  );
}
