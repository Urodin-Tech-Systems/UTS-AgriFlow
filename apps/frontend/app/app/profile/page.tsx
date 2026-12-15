"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/features/auth/AuthProvider";
import { authService } from "@/services/auth";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { ApiError } from "@/lib/api";
import { compactErrors, confirmPasswordError, passwordError, requiredError } from "@/lib/validation";

export default function ProfilePage() {
  const { user, setUser, logout, refresh } = useAuth();
  const router = useRouter();
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [nameBusy, setNameBusy] = useState(false);
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [pwErrors, setPwErrors] = useState<Record<string, string>>({});
  const [pwBusy, setPwBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [resent, setResent] = useState(false);

  function messageOf(err: unknown, fallback: string) { return err instanceof ApiError ? err.detail : fallback; }

  async function onSaveName(event: FormEvent) {
    event.preventDefault();
    setError(null); setNotice(null);
    if (requiredError(fullName, "Full name")) { setError(requiredError(fullName, "Full name")!); return; }
    setNameBusy(true);
    try { setUser(await authService.updateProfile(fullName.trim())); setNotice("Profile updated."); }
    catch (err) { setError(messageOf(err, "Profile could not be updated.")); }
    finally { setNameBusy(false); }
  }

  async function onChangePassword(event: FormEvent) {
    event.preventDefault();
    const fieldErrors = compactErrors({
      current_password: requiredError(current, "Current password"),
      new_password: passwordError(next),
      confirmation: confirmPasswordError(next, confirmation),
    });
    setPwErrors(fieldErrors); setError(null); setNotice(null);
    if (Object.keys(fieldErrors).length) return;
    setPwBusy(true);
    try {
      await authService.changePassword(current, next);
      setCurrent(""); setNext(""); setConfirmation("");
      setNotice("Password changed. Other sessions were signed out where the backend supports it.");
      await refresh();
    } catch (err) {
      if (err instanceof ApiError && err.fieldMessage("new_password")) setPwErrors((e) => ({ ...e, new_password: err.fieldMessage("new_password")! }));
      else setError(messageOf(err, "Password could not be changed."));
    } finally { setPwBusy(false); }
  }

  async function onLogout() { await logout(); router.replace("/login"); }

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Account" title="My profile" description="This is your individual AgriFlow identity, independent of any organisation membership." />
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {error ? <Alert variant="error">{error}</Alert> : null}
      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="font-semibold text-ink">{user?.full_name || "—"}</p>
            <p className="text-sm text-inksoft">{user?.email}</p>
            {user ? <p className="mt-1 text-xs text-muted">Member since {user.date_joined.slice(0, 10)}</p> : null}
          </div>
          {user?.email_verified ? <Badge tone="success">Email verified</Badge> : <Badge tone="warning">Email unverified</Badge>}
        </div>
        {user && !user.email_verified ? (
          <div className="mt-4">
            <Alert variant="warning" title="Verification required for organisation creation">Unverified accounts can sign in, but organisation creation requires a verified email. <Link href="/verify-email" className="font-medium underline">Verify now</Link></Alert>
            <Button variant="secondary" size="sm" className="mt-3" onClick={() => { void authService.resendVerification().then(() => setResent(true)).catch(() => setResent(false)); }}>Resend verification email</Button>
            {resent ? <p role="status" className="mt-2 text-sm text-success">Verification email requested.</p> : null}
          </div>
        ) : null}
        <form onSubmit={onSaveName} noValidate className="mt-5 flex flex-wrap items-end gap-3">
          <div className="min-w-56 flex-1">
            <FormField id="full_name" label="Full name">
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </FormField>
          </div>
          <Button type="submit" loading={nameBusy}>Save name</Button>
        </form>
      </Card>
      <Card className="p-5">
        <h2 className="font-semibold text-ink">Change password</h2>
        <form onSubmit={onChangePassword} noValidate className="mt-4 max-w-md space-y-4">
          <FormField id="current_password" label="Current password" error={pwErrors.current_password}>
            <PasswordInput value={current} onChange={(e) => setCurrent(e.target.value)} />
          </FormField>
          <FormField id="new_password" label="New password" error={pwErrors.new_password}>
            <PasswordInput autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} />
          </FormField>
          <FormField id="confirmation" label="Confirm new password" error={pwErrors.confirmation}>
            <PasswordInput autoComplete="new-password" value={confirmation} onChange={(e) => setConfirmation(e.target.value)} />
          </FormField>
          <Button type="submit" loading={pwBusy}>Change password</Button>
        </form>
        <div className="mt-6 border-t border-line pt-4">
          <Button variant="danger" onClick={() => void onLogout()}>Sign out</Button>
        </div>
      </Card>
    </div>
  );
}
