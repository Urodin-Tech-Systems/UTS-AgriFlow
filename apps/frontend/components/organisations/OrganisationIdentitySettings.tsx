"use client";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { organisationService, type DomainChallenge, type EmailDomain, type OrganisationInvitation } from "@/services/organisations";
import { ApiError } from "@/lib/api";
import { Card } from "@/components/ui/Card";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";

function detail(error: unknown) { return error instanceof ApiError ? error.detail : "The request could not be completed."; }

export function OrganisationIdentitySettings({ organisationId }: { organisationId: string }) {
  const [email, setEmail] = useState("");
  const [domain, setDomain] = useState("");
  const [invitations, setInvitations] = useState<OrganisationInvitation[]>([]);
  const [domains, setDomains] = useState<EmailDomain[]>([]);
  const [challenge, setChallenge] = useState<DomainChallenge | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const results = await Promise.allSettled([
      organisationService.invitations(organisationId),
      organisationService.emailDomains(organisationId),
    ]);
    if (results[0].status === "fulfilled") setInvitations(results[0].value);
    if (results[1].status === "fulfilled") setDomains(results[1].value);
    if (results.some((result) => result.status === "rejected")) setError("Some identity settings could not be loaded. Check that your role has invitation and organisation-management permissions.");
  }, [organisationId]);
  useEffect(() => { void load(); }, [load]);

  async function invite(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(null); setNotice(null);
    try {
      await organisationService.invite(organisationId, { email: email.trim() });
      setEmail(""); setNotice("Invitation created. Delivery is handled by the email outbox."); await load();
    } catch (err) { setError(detail(err)); } finally { setBusy(false); }
  }
  async function revoke(invitationId: string) {
    setBusy(true); setError(null);
    try { await organisationService.revokeInvitation(organisationId, invitationId); setNotice("Invitation revoked."); await load(); }
    catch (err) { setError(detail(err)); } finally { setBusy(false); }
  }
  async function startDomain(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(null); setNotice(null); setChallenge(null);
    try {
      const result = await organisationService.startDomainVerification(organisationId, domain.trim());
      if (result.verified) {
        setChallenge(null);
        setNotice("This domain is already verified for the organisation.");
      } else {
        setChallenge(result);
        setNotice("Add the DNS TXT record below, allow it to propagate, then verify.");
      }
      await load();
    } catch (err) { setError(detail(err)); } finally { setBusy(false); }
  }
  async function verifyDomain(domainId: string) {
    setBusy(true); setError(null); setNotice(null);
    try { await organisationService.verifyDomain(organisationId, domainId); setNotice("Domain ownership verified."); setChallenge(null); await load(); }
    catch (err) { setError(detail(err)); } finally { setBusy(false); }
  }

  return <div className="space-y-5">
    {error ? <Alert variant="error">{error}</Alert> : null}
    {notice ? <Alert variant="success">{notice}</Alert> : null}
    <Card className="p-5">
      <h2 className="font-semibold text-ink">Member invitations</h2>
      <p className="mt-1 text-sm text-inksoft">Invite an existing AgriFlow user or someone who needs to register. Membership is activated only after the invited person verifies their email and accepts.</p>
      <form onSubmit={(event) => void invite(event)} className="mt-4 flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1"><FormField id="invite-email-address" label="Email address"><Input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="person@example.com" /></FormField></div>
        <Button type="submit" loading={busy}>Send invitation</Button>
      </form>
      <div className="mt-4 space-y-2">
        {invitations.map((item) => <div key={item.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-line p-3">
          <div><p className="text-sm font-medium text-ink">{item.email}</p><p className="text-xs text-inksoft">{item.status} · expires {new Date(item.expires_at).toLocaleString()}</p></div>
          {item.status === "pending" ? <Button size="sm" variant="danger" loading={busy} onClick={() => void revoke(item.id)}>Revoke</Button> : null}
        </div>)}
        {invitations.length === 0 ? <p className="text-sm text-inksoft">No invitations to display.</p> : null}
      </div>
    </Card>
    <Card className="p-5">
      <h2 className="font-semibold text-ink">Organisation email domains</h2>
      <p className="mt-1 text-sm text-inksoft">Register domains your organisation controls using DNS TXT verification. This proves domain ownership only; it never automatically grants organisation membership or permissions. Personal email addresses remain supported.</p>
      <form onSubmit={(event) => void startDomain(event)} className="mt-4 flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1"><FormField id="email-domain" label="Domain name"><Input required value={domain} onChange={(event) => setDomain(event.target.value)} placeholder="example.org" /></FormField></div>
        <Button type="submit" loading={busy}>Generate DNS challenge</Button>
      </form>
      {challenge ? <div className="mt-4 rounded-lg border border-line bg-surface-muted p-3 text-sm">
        <p className="font-medium text-ink">Publish this DNS record</p>
        <dl className="mt-2 grid gap-2 sm:grid-cols-[110px_1fr]"><dt className="text-inksoft">Type</dt><dd>{challenge.record_type}</dd><dt className="text-inksoft">Name / host</dt><dd className="break-all font-mono">{challenge.record_name}</dd><dt className="text-inksoft">Value</dt><dd className="break-all font-mono">{challenge.record_value}</dd></dl>
        <p className="mt-2 text-xs text-inksoft">Expires {new Date(challenge.expires_at).toLocaleString()}.</p>
        <Button size="sm" className="mt-3" loading={busy} onClick={() => void verifyDomain(challenge.id)}>Check DNS and verify</Button>
      </div> : null}
      <div className="mt-4 space-y-2">
        {domains.map((item) => <div key={item.id} className="flex items-center justify-between gap-2 rounded-lg border border-line p-3"><span className="text-sm font-medium text-ink">{item.domain}</span><span className={item.verified ? "text-xs font-medium text-success" : "text-xs text-inksoft"}>{item.verified ? "Verified" : "Pending verification"}</span></div>)}
        {domains.length === 0 ? <p className="text-sm text-inksoft">No organisation domains registered.</p> : null}
      </div>
    </Card>
  </div>;
}
