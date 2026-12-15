"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { organisationService } from "@/services/organisations";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { EmptyState } from "@/components/ui/EmptyState";
import { LoadingState } from "@/components/ui/LoadingState";
import { Button } from "@/components/ui/Button";
import { ApiError } from "@/lib/api";
import type { MyOrganisation } from "@/lib/types";

export default function WorkspacePage() {
  const { user } = useAuth();
  const [organisations, setOrganisations] = useState<MyOrganisation[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    organisationService.mine()
      .then((mine) => { if (active) setOrganisations(mine); })
      .catch((err: unknown) => { if (active) setError(err instanceof ApiError ? err.detail : "Could not load your organisations."); });
    return () => { active = false; };
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Workspace" title={`Welcome${user?.full_name ? `, ${user.full_name.split(" ")[0]}` : ""}`}
        description="Your individual account is separate from your organisation memberships. The backend verifies membership and permissions for every organisation request." />
      {user && !user.email_verified ? (
        <Alert variant="warning" title="Email not verified">Verify your email address to create an organisation. <Link href="/verify-email" className="font-medium underline">Open verification</Link>.</Alert>
      ) : null}
      {error ? <Alert variant="error">{error}</Alert> : null}
      {!organisations && !error ? <LoadingState label="Loading your organisations..." /> : null}
      {organisations && organisations.length === 0 ? (
        <EmptyState title="You do not belong to an organisation yet"
          description="Create an organisation (requires a verified email) or accept an invitation from an organisation administrator."
          action={<Link href="/app/organisations"><Button>Create or join an organisation</Button></Link>} />
      ) : null}
      {organisations && organisations.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2">
          {organisations.map((org) => (
            <Card key={org.id} className="p-5">
              <div className="flex items-start justify-between gap-3">
                <h2 className="font-semibold text-ink">{org.name}</h2>
                <Badge tone={org.status === "active" ? "success" : "warning"}>{org.status}</Badge>
              </div>
              <p className="mt-1 text-sm capitalize text-inksoft">{org.organisation_type || "Organisation"} &middot; membership {org.membership_status}</p>
              <p className="mt-2 text-sm text-inksoft">{org.roles.length ? `Roles: ${org.roles.join(", ")}` : "Roles: none assigned"}</p>
              <div className="mt-4"><Link href={`/app/organisations/${org.id}`} className="text-sm font-medium text-field-dark hover:underline">Open organisation</Link></div>
            </Card>
          ))}
        </div>
      ) : null}
    </div>
  );
}
