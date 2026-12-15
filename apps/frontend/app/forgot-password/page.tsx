"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { AuthShell } from "@/components/layout/AuthShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { authService } from "@/services/auth";
import { ApiError } from "@/lib/api";
import { compactErrors, emailError } from "@/lib/validation";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const fieldErrors = compactErrors({ email: emailError(email) });
    setErrors(fieldErrors); setFormError(null);
    if (Object.keys(fieldErrors).length) return;
    setBusy(true);
    try {
      await authService.requestPasswordReset(email.trim());
      // Enumeration-safe: the same confirmation is shown regardless of account existence.
      setSent(true);
    } catch (err) {
      setFormError(err instanceof ApiError ? err.detail : "The request could not be completed.");
    } finally { setBusy(false); }
  }

  return (
    <AuthShell title="Reset your password" description="Enter your account email. If an account exists, a single-use reset token will be sent."
      footer={<Link href="/login" className="font-medium text-field-dark hover:underline">Back to sign in</Link>}>
      {sent ? (
        <Alert variant="success" title="Check your email">If an account exists for that email address, a password-reset token has been sent. Tokens expire after one hour and can be used once.</Alert>
      ) : (
        <form onSubmit={onSubmit} noValidate className="space-y-4">
          {formError ? <Alert variant="error">{formError}</Alert> : null}
          <FormField id="email" label="Email address" error={errors.email}>
            <Input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" />
          </FormField>
          <Button type="submit" loading={busy} className="w-full">Send reset token</Button>
        </form>
      )}
    </AuthShell>
  );
}
