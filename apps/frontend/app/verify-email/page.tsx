"use client";
import Link from "next/link";
import { Suspense, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AuthShell } from "@/components/layout/AuthShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/features/auth/AuthProvider";
import { authService } from "@/services/auth";
import { postLoginPath } from "@/lib/guards";
import { ApiError } from "@/lib/api";
import { optionalTokenError } from "@/lib/validation";
type Status = "idle" | "working" | "success" | "error";
function VerifyForm() {
  const params = useSearchParams();
  const router = useRouter();
  const { user, refresh } = useAuth();
  const [token, setToken] = useState(params.get("token") ?? "");
  const [status, setStatus] = useState<Status>("idle");
  const [message, setMessage] = useState<string | null>(null);
  const [resent, setResent] = useState(false);
  const attempted = useRef(false);
  async function verify(value: string) {
    setStatus("working"); setMessage(null);
    try {
      await authService.verifyEmail(value.trim());
      setStatus("success");
      await refresh();
      const next = params.get("next");
      if (next && postLoginPath(next) === next) router.replace(next);
    } catch (err) {
      setStatus("error");
      setMessage(err instanceof ApiError ? err.detail : "Invalid or expired token.");
    }
  }
  useEffect(() => {
    const initial = params.get("token");
    if (initial && !attempted.current) { attempted.current = true; void verify(initial); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  async function onResend() {
    try { await authService.resendVerification(); setResent(true); } catch { setResent(false); }
  }
  return <div className="space-y-4">
    {status === "success" ? <Alert variant="success" title="Email verified">Your email address is verified. {params.get("next") && postLoginPath(params.get("next")) === params.get("next") ? "Continuing to your invitation..." : <Link href="/app" className="font-medium text-field-dark underline">Continue to your workspace</Link>}.</Alert> : null}
    {status === "error" && message ? <Alert variant="error">{message}</Alert> : null}
    {status !== "success" ? <form onSubmit={(e) => { e.preventDefault(); if (!optionalTokenError(token)) void verify(token); }} noValidate className="space-y-4">
      <FormField id="token" label="Verification token" hint="Paste the token from your verification email if the link did not complete automatically."><Input autoComplete="off" value={token} onChange={(e) => setToken(e.target.value)} /></FormField>
      <Button type="submit" loading={status === "working"} className="w-full">Verify email</Button>
    </form> : null}
    {user && !user.email_verified ? <div className="text-sm text-inksoft">
      <p>Signed in as {user.email} (unverified). Verification is required before creating an organisation.</p>
      <Button variant="secondary" size="sm" className="mt-2" onClick={() => void onResend()}>Resend verification email</Button>
      {resent ? <p className="mt-2 text-success" role="status">Verification email requested.</p> : null}
    </div> : null}
  </div>;
}
export default function VerifyEmailPage() {
  return <AuthShell title="Verify your email" description="Verification confirms ownership of the email address on your individual account."><Suspense fallback={null}><VerifyForm /></Suspense></AuthShell>;
}
