"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/features/auth/AuthProvider";
import { organisationService } from "@/services/organisations";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { LoadingState } from "@/components/ui/LoadingState";
import { ApiError } from "@/lib/api";
import { compactErrors, optionalTokenError, requiredError } from "@/lib/validation";
import type { MyOrganisation } from "@/lib/types";

export default function OrganisationsPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [organisations, setOrganisations] = useState<MyOrganisation[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [orgType, setOrgType] = useState("");
  const [createErrors, setCreateErrors] = useState<Record<string, string>>({});
  const [createBusy, setCreateBusy] = useState(false);
  const [switchBusyId, setSwitchBusyId] = useState<string | null>(null);
  const [token, setToken] = useState("");
  const [tokenError, setTokenError] = useState<string | null>(null);
  const [acceptBusy, setAcceptBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    try { setOrganisations(await organisationService.mine()); setError(null); }
    catch (err) { setError(err instanceof ApiError ? err.detail : "Could not load your organisations."); }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    const fieldErrors = compactErrors({ name: requiredError(name, "Organisation name") });
    setCreateErrors(fieldErrors);
    if (Object.keys(fieldErrors).length) return;
    setCreateBusy(true); setError(null);
    try {
      const created = await organisationService.create({ name: name.trim(), organisation_type: orgType.trim() });
      setName(""); setOrgType("");
      await load();
      router.push(`/app/organisations/${created.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Organisation could not be created.");
    } finally { setCreateBusy(false); }
  }

  async function onSwitch(id: string) {
    setSwitchBusyId(id); setError(null);
    try { await organisationService.switchTo(id); router.refresh(); }
    catch (err) { setError(err instanceof ApiError ? err.detail : "Could not switch organisation."); }
    finally { setSwitchBusyId(null); }
  }

  async function onAccept(event: FormEvent) {
    event.preventDefault();
    setTokenError(optionalTokenError(token) ?? null); setNotice(null);
    if (optionalTokenError(token)) return;
    setAcceptBusy(true);
    try {
      const membership = await organisationService.acceptInvitation(token.trim());
      setNotice("Invitation accepted. The organisation now appears in your list.");
      setToken("");
      await load();
      router.push(`/app/organisations/${membership.organisation_id}`);
    } catch (err) {
      // PR-A returns 400 on PostgreSQL and 403 on SQLite for a wrong-account token; both are shown as presented.
      setTokenError(err instanceof ApiError ? err.detail : "Invitation could not be accepted.");
    } finally { setAcceptBusy(false); }
  }

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Organisations" title="Your organisations" description="Memberships grant organisation access. Signing in alone does not." />
      {error ? <Alert variant="error">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {!organisations ? <LoadingState label="Loading your organisations..." /> : (
        <div className="space-y-3">
          {organisations.length === 0 ? <p className="text-sm text-inksoft">No memberships yet. Create an organisation below or accept an invitation.</p> : null}
          {organisations.map((org) => (
            <Card key={org.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
              <div>
                <p className="font-semibold text-ink">{org.name}</p>
                <p className="text-sm capitalize text-inksoft">{org.organisation_type || "Organisation"} &middot; {org.membership_status} &middot; {org.roles.join(", ") || "no roles"}</p>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone={org.status === "active" ? "success" : "warning"}>{org.status}</Badge>
                <Button variant="secondary" size="sm" loading={switchBusyId === org.id} onClick={() => void onSwitch(org.id)}>Make active</Button>
                <Link href={`/app/organisations/${org.id}`}><Button variant="ghost" size="sm">Open</Button></Link>
              </div>
            </Card>
          ))}
        </div>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="font-semibold text-ink">Create an organisation</h2>
          {user && !user.email_verified ? (
            <div className="mt-3"><Alert variant="warning" title="Verified email required">The backend requires a verified email address before an organisation can be created. <Link href="/verify-email" className="font-medium underline">Verify your email</Link>.</Alert></div>
          ) : (
            <form onSubmit={onCreate} noValidate className="mt-4 space-y-4">
              <FormField id="org-name" label="Organisation name" error={createErrors.name}>
                <Input value={name} onChange={(e) => setName(e.target.value)} />
              </FormField>
              <FormField id="org-type" label="Organisation type (optional)" hint="For example: trader, aggregator, cooperative.">
                <Input value={orgType} onChange={(e) => setOrgType(e.target.value)} />
              </FormField>
              <Button type="submit" loading={createBusy}>Create organisation</Button>
            </form>
          )}
        </Card>
        <Card className="p-5">
          <h2 className="font-semibold text-ink">Accept an invitation</h2>
          <p className="mt-1 text-sm text-inksoft">Paste the single-use invitation token from your invitation email. It must be accepted while signed in with the invited email address.</p>
          <form onSubmit={onAccept} noValidate className="mt-4 space-y-4">
            <FormField id="invitation-token" label="Invitation token" error={tokenError ?? undefined}>
              <Input autoComplete="off" value={token} onChange={(e) => setToken(e.target.value)} />
            </FormField>
            <Button type="submit" variant="secondary" loading={acceptBusy}>Accept invitation</Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
