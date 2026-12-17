"use client";
import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AuthShell } from "@/components/layout/AuthShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { useAuth } from "@/features/auth/AuthProvider";
import { authService } from "@/services/auth";
import { ApiError } from "@/lib/api";
import { compactErrors, confirmPasswordError, emailError, passwordError, requiredError } from "@/lib/validation";

export default function RegisterPage() {
  const router = useRouter();
  const { setUser } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [invitationToken, setInvitationToken] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setInvitationToken(params.get("invitation_token") ?? "");
    setEmail(params.get("email") ?? "");
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const fieldErrors = compactErrors({
      full_name: requiredError(fullName, "Full name"),
      email: emailError(email),
      password: passwordError(password),
      confirmation: confirmPasswordError(password, confirmation),
    });
    setErrors(fieldErrors); setFormError(null);
    if (Object.keys(fieldErrors).length) return;
    setBusy(true);
    try {
      await authService.register({
        email: email.trim(), password, full_name: fullName.trim(),
        ...(invitationToken ? { invitation_token: invitationToken } : {}),
      });
      const user = await authService.login({ email: email.trim(), password });
      setUser(user);
      if (invitationToken) {
        const next = "/accept-invitation?token=" + encodeURIComponent(invitationToken) + "&email=" + encodeURIComponent(email.trim());
        router.replace("/verify-email?next=" + encodeURIComponent(next));
      } else {
        router.replace("/verify-email");
      }
    } catch (err) {
      if (err instanceof ApiError && err.fieldMessage("email")) setErrors((e) => ({ ...e, email: err.fieldMessage("email")! }));
      else if (err instanceof ApiError && err.fieldMessage("password")) setErrors((e) => ({ ...e, password: err.fieldMessage("password")! }));
      else setFormError(err instanceof ApiError ? err.detail : "Registration failed. Please try again.");
    } finally { setBusy(false); }
  }

  return <AuthShell title="Create your account" description="Use one individual account across your organisations. You can register with a personal or organisation email address."
    footer={<>Already registered? <Link href={invitationToken ? "/login?next=" + encodeURIComponent("/accept-invitation?token=" + invitationToken + "&email=" + email) + "&email=" + encodeURIComponent(email) : "/login"} className="font-medium text-field-dark hover:underline">Sign in</Link></>}>
    <form onSubmit={onSubmit} noValidate className="space-y-4">
      {invitationToken ? <Alert variant="success">You are registering from an organisation invitation. Verify your email to activate the membership.</Alert> : null}
      {formError ? <Alert variant="error">{formError}</Alert> : null}
      <FormField id="full_name" label="Full name" error={errors.full_name}><Input autoComplete="name" value={fullName} onChange={(e) => setFullName(e.target.value)} /></FormField>
      <FormField id="email" label="Email address" error={errors.email}><Input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></FormField>
      <FormField id="password" label="Password" error={errors.password} hint="At least 8 characters; not entirely numeric. The server applies the full password policy."><PasswordInput autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} /></FormField>
      <FormField id="confirmation" label="Confirm password" error={errors.confirmation}><PasswordInput autoComplete="new-password" value={confirmation} onChange={(e) => setConfirmation(e.target.value)} /></FormField>
      <Button type="submit" loading={busy} className="w-full">Create account</Button>
    </form>
  </AuthShell>;
}
