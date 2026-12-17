"use client";

import Link from "next/link";
import { Suspense, useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AuthShell } from "@/components/layout/AuthShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { useAuth } from "@/features/auth/AuthProvider";
import { authService } from "@/services/auth";
import { ApiError } from "@/lib/api";
import { postLoginPath } from "@/lib/guards";
import { compactErrors, emailError, requiredError } from "@/lib/validation";

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const { setUser } = useAuth();
  const [email, setEmail] = useState(params.get("email") ?? "");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const fieldErrors = compactErrors({ email: emailError(email), password: requiredError(password, "Password") });
    setErrors(fieldErrors); setFormError(null);
    if (Object.keys(fieldErrors).length) return;
    setBusy(true);
    try {
      const user = await authService.login({ email: email.trim(), password });
      setUser(user);
      router.replace(postLoginPath(params.get("next")));
    } catch (err) {
      setFormError(err instanceof ApiError ? err.detail : "Sign-in failed. Please try again.");
    } finally { setBusy(false); }
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-4">
      {formError ? <Alert variant="error">{formError}</Alert> : null}
      <FormField id="email" label="Email address" error={errors.email}>
        <Input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" />
      </FormField>
      <FormField id="password" label="Password" error={errors.password}>
        <PasswordInput value={password} onChange={(e) => setPassword(e.target.value)} />
      </FormField>
      <div className="flex justify-end"><Link href="/forgot-password" className="text-sm font-medium text-field-dark hover:underline">Forgot password?</Link></div>
      <Button type="submit" loading={busy} className="w-full">Sign in</Button>
    </form>
  );
}

export default function LoginPage() {
  return (
    <AuthShell title="Sign in to AgriFlow" description="Use your individual account. Organisation access is granted by membership, separately from sign-in."
      footer={<>No account? <Link href="/register" className="font-medium text-field-dark hover:underline">Create one</Link></>}>
      <Suspense fallback={null}><LoginForm /></Suspense>
    </AuthShell>
  );
}
