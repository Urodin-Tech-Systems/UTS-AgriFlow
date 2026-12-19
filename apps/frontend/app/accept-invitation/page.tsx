"use client";
import Link from "next/link";
import { Suspense, useEffect, useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AuthShell } from "@/components/layout/AuthShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/features/auth/AuthProvider";
import { organisationService, type InvitationInfo } from "@/services/organisations";
import { ApiError } from "@/lib/api";

function InvitationForm() {
  const params = useSearchParams();
  const router = useRouter();
  const token = params.get("token") ?? "";
  const { user, loading, refresh, logout } = useAuth();
  const [email, setEmail] = useState(params.get("email") ?? "");
  const [info, setInfo] = useState<InvitationInfo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [inspecting, setInspecting] = useState(false);

  useEffect(() => {
    if (!token) setError("This invitation link is missing its token.");
  }, [token]);

  async function inspect(event?: FormEvent) {
    event?.preventDefault();
    if (!token || !email.trim()) {
      setError(!token ? "This invitation link is missing its token." : "Enter the invited email address first.");
      return;
    }
    setInspecting(true);
    setError(null);
    setInfo(null);
    setNotice(null);
    try {
      const value = await organisationService.inspectInvitation(email.trim(), token);
      setInfo(value);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Invitation could not be checked.");
    } finally {
      setInspecting(false);
    }
  }

  async function switchAccount() {
    await logout();
    router.replace("/login?next=" + encodeURIComponent(next) + "&email=" + encodeURIComponent(email));
  }

  async function accept() {
    setBusy(true); setError(null); setNotice(null);
    try {
      await organisationService.acceptInvitation(token);
      await refresh();
      setNotice("Invitation accepted. Your organisation membership is now active.");
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Invitation could not be accepted.");
    } finally {
      setBusy(false);
    }
  }

  const query = "?invitation_token=" + encodeURIComponent(token) + "&email=" + encodeURIComponent(email);
  const next = "/accept-invitation?token=" + encodeURIComponent(token) + "&email=" + encodeURIComponent(email);

  return <div className="space-y-4">
    {!token ? <Alert variant="error">{error}</Alert> : null}
    <form onSubmit={(event) => void inspect(event)} className="space-y-3">
      <FormField id="invite-email" label="Invited email address" hint="Enter the exact address that received this invitation.">
        <Input type="email" autoComplete="email" required value={email} onChange={(event) => { setEmail(event.target.value); setInfo(null); setError(null); }} />
      </FormField>
      <Button type="submit" className="w-full" loading={inspecting} disabled={!token || !email.trim()}>
        Check invitation
      </Button>
    </form>
    {info ? <Alert variant="success" title="Invitation confirmed">You have been invited to join {info.organisation.name} as {info.email}.</Alert> : null}
    {error && token ? <Alert variant="error">{error}</Alert> : null}
    {notice ? <Alert variant="success">{notice} <Link href="/app" className="underline">Go to workspace</Link>.</Alert> : null}
    {!loading && user ? (user.email.toLowerCase() !== email.trim().toLowerCase()
      ? <div className="space-y-2"><Alert variant="warning">You are signed in as {user.email}. Sign in with the invited address to accept this invitation.</Alert><Button variant="secondary" className="w-full" onClick={() => void switchAccount()}>Switch account</Button></div>
      : !user.email_verified
        ? <Alert variant="warning">Verify your email before accepting. <Link className="underline" href={"/verify-email?next=" + encodeURIComponent(next)}>Open email verification</Link>.</Alert>
        : <Button className="w-full" loading={busy} disabled={!info || inspecting} onClick={() => void accept()}>Accept invitation</Button>) : null}
    {!loading && !user && info ? <div className="space-y-2">
      <Link className="block text-center text-sm font-medium text-field-dark underline" href={"/register" + query}>Create an account with this invitation</Link>
      <Link className="block text-center text-sm font-medium text-field-dark underline" href={"/login?next=" + encodeURIComponent(next) + "&email=" + encodeURIComponent(email)}>Already have an account? Sign in</Link>
    </div> : null}
  </div>;
}

export default function AcceptInvitationPage() {
  return <AuthShell title="Join an organisation" description="Invitation access is tied to the invited email address. Email verification is required before membership is activated."><Suspense fallback={null}><InvitationForm /></Suspense></AuthShell>;
}
