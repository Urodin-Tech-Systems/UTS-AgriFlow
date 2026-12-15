"use client";

import { RequireAuth } from "@/features/auth/AuthProvider";
import { AppShell } from "@/components/layout/AppShell";

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireAuth>
      <AppShell>{children}</AppShell>
    </RequireAuth>
  );
}
