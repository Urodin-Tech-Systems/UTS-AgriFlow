import Link from "next/link";
import type { ReactNode } from "react";
import { Card } from "@/components/ui/Card";

/** Centred brand + card frame for unauthenticated pages. */
export function AuthShell({ title, description, children, footer }: { title: string; description: string; children: ReactNode; footer?: ReactNode }) {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-md flex-col justify-center px-4 py-10 sm:px-6">
      <Link href="/" className="mb-6 text-center">
        <span className="text-lg font-bold tracking-tight text-forest">UTS <span className="text-field">AgriFlow</span></span>
        <span className="mt-1 block text-xs text-muted">Connecting Agricultural Markets. Powering Agricultural Trade.</span>
      </Link>
      <Card className="p-6 sm:p-8">
        <h1 className="text-xl font-bold text-ink">{title}</h1>
        <p className="mt-1.5 text-sm text-inksoft">{description}</p>
        <div className="mt-6">{children}</div>
      </Card>
      {footer ? <div className="mt-5 text-center text-sm text-inksoft">{footer}</div> : null}
    </main>
  );
}
