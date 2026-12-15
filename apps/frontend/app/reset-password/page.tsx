"use client";

import Link from "next/link";
import { Suspense, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { AuthShell } from "@/components/layout/AuthShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { authService } from "@/services/auth";
import { ApiError } from "@/lib/api";
import { compactErrors, confirmPasswordError, optionalTokenError, passwordError } from "@/lib/validation";

function ResetForm() {
  const params = useSearchParams();
  const [token, setToken] = useState(params.get("token") ?? "");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const fieldErrors = compactErrors({
      token: optionalTokenError(token),
      new_password: passwordError(password),
      confirmation: confirmPasswordError(password, confirmation),
    });
    setErrors(fieldErrors); setFormError(null);
    if (Object.keys(fieldErrors).length) return;
    setBusy(true);
    try {
      await authService.confirmPasswordReset(token.trim(), password);
      setDone(true);
    } catch (err) {
      if (err instanceof ApiError && err.fieldMessage("new_password")) setErrors((e) => ({ ...e, new_password: err.fieldMessage("new_password")! }));
      else setFormError(err instanceof ApiError ? err.detail : "Password reset failed.");
    } finally { setBusy(false); }
  }

  if (done) {
    return <Alert variant="success" title="Password updated">Your password has been changed and existing sessions were signed out. <Link href="/login" className="font-medium text-field-dark underline">Sign in with the new password</Link>.</Alert>;
  }
  return (
    <form onSubmit={onSubmit} noValidate className="space-y-4">
      {formError ? <Alert variant="error">{formError}</Alert> : null}
      <FormField id="token" label="Reset token" error={errors.token} hint="Paste the token from your password-reset email. It is single-use and expires after one hour.">
        <Input autoComplete="off" value={token} onChange={(e) => setToken(e.target.value)} />
      </FormField>
      <FormField id="new_password" label="New password" error={errors.new_password}>
        <PasswordInput autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
      </FormField>
      <FormField id="confirmation" label="Confirm new password" error={errors.confirmation}>
        <PasswordInput autoComplete="new-password" value={confirmation} onChange={(e) => setConfirmation(e.target.value)} />
      </FormField>
      <Button type="submit" loading={busy} className="w-full">Set new password</Button>
    </form>
  );
}

export default function ResetPasswordPage() {
  return (
    <AuthShell title="Set a new password" description="Use the token from your reset email."
      footer={<Link href="/login" className="font-medium text-field-dark hover:underline">Back to sign in</Link>}>
      <Suspense fallback={null}><ResetForm /></Suspense>
    </AuthShell>
  );
}
