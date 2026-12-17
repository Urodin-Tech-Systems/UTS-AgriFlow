"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { OrganisationSwitcher } from "./OrganisationSwitcher";

const NAV = [
  { href: "/app", label: "Workspace" },
  { href: "/app/organisations", label: "Organisations" },
  { href: "/app/catalogue", label: "Commodity catalogue" },
  { href: "/app/producers", label: "Producers & suppliers" },
  { href: "/app/procurement", label: "Procurement" },
  { href: "/app/aggregation", label: "Aggregation" },
  { href: "/app/warehouses", label: "Warehouses" },
  { href: "/app/inventory", label: "Inventory" },
  { href: "/app/profile", label: "My profile" },
] as const;

const PLANNED = ["Marketplace", "Logistics", "Finance"] as const;

function NavList({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname() ?? "";
  return (
    <nav aria-label="Workspace" className="space-y-1">
      {NAV.map((item) => {
        const active = pathname === item.href;
        return (
          <Link key={item.href} href={item.href} onClick={onNavigate} aria-current={active ? "page" : undefined}
            className={`block rounded-lg px-3 py-2 text-sm font-medium ${active ? "bg-field-light text-forest" : "text-inksoft hover:bg-field-light hover:text-forest"}`}>
            {item.label}
          </Link>
        );
      })}
      <p className="px-3 pt-4 text-xs font-semibold uppercase tracking-wide text-muted">Future modules</p>
      {PLANNED.map((label) => (
        <span key={label} aria-disabled="true" title="Planned — not yet available"
          className="flex items-center justify-between rounded-lg px-3 py-2 text-sm text-muted">
          {label}<Badge tone="neutral">Planned</Badge>
        </span>
      ))}
    </nav>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  async function onLogout() {
    await logout();
    router.replace("/login");
  }

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
      <aside className="sticky top-0 hidden h-screen overflow-y-auto border-r border-line bg-surface p-4 lg:block">
        <Link href="/app" className="px-2 text-base font-bold text-forest">UTS <span className="text-field">AgriFlow</span></Link>
        <div className="mt-5"><OrganisationSwitcher /></div>
        <div className="mt-5"><NavList /></div>
      </aside>
      <div className="min-w-0">
        <header className="sticky top-0 z-10 border-b border-line bg-surface/95 px-4 py-3 sm:px-6">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 lg:hidden">
              <button type="button" aria-expanded={mobileOpen} aria-controls="mobile-nav" onClick={() => setMobileOpen((v) => !v)}
                className="rounded-lg border border-line px-3 py-1.5 text-sm font-medium text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-field">
                Menu
              </button>
              <span className="font-bold text-forest">UTS <span className="text-field">AgriFlow</span></span>
            </div>
            <p className="hidden text-sm text-inksoft lg:block">Signed in as <span className="font-medium text-ink">{user?.full_name || user?.email}</span></p>
            <div className="flex items-center gap-2">
              {user && !user.email_verified ? <Badge tone="warning">Email unverified</Badge> : null}
              <Button variant="ghost" size="sm" onClick={() => void onLogout()}>Sign out</Button>
            </div>
          </div>
          {mobileOpen ? (
            <div id="mobile-nav" className="mt-3 space-y-4 border-t border-line pt-4 lg:hidden">
              <OrganisationSwitcher />
              <NavList onNavigate={() => setMobileOpen(false)} />
            </div>
          ) : null}
        </header>
        <main className="mx-auto w-full max-w-5xl px-4 py-6 sm:px-6">{children}</main>
      </div>
    </div>
  );
}
