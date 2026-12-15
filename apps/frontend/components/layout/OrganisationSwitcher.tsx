"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { organisationService } from "@/services/organisations";
import { ApiError } from "@/lib/api";
import type { MyOrganisation } from "@/lib/types";

/**
 * Organisation switcher. Switching asks the backend to verify membership
 * and set the active organisation in the server session; a 403 response
 * leaves the current context unchanged. Membership is never decided here.
 */
export function OrganisationSwitcher() {
  const [organisations, setOrganisations] = useState<MyOrganisation[]>([]);
  const [activeId, setActiveId] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  const load = useCallback(async () => {
    try {
      const mine = await organisationService.mine();
      setOrganisations(mine);
      setActiveId((current) => current || mine[0]?.id || "");
    } catch { /* backend unavailable: show no switcher options */ }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function onChange(nextId: string) {
    setBusy(true); setError(null);
    try {
      const switched = await organisationService.switchTo(nextId);
      setActiveId(switched.id);
      router.refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Could not switch organisation.");
    } finally { setBusy(false); }
  }

  if (organisations.length === 0) {
    return <p className="text-xs text-inksoft">No organisation memberships yet.</p>;
  }
  return (
    <div>
      <label htmlFor="org-switcher" className="block text-xs font-semibold uppercase tracking-wide text-inksoft">Active organisation</label>
      <select id="org-switcher" value={activeId} disabled={busy} onChange={(e) => void onChange(e.target.value)}
        className="mt-1 h-10 w-full rounded-lg border border-line bg-surface px-2 text-sm text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted">
        {organisations.map((o) => <option key={o.id} value={o.id}>{o.name} ({o.membership_status})</option>)}
      </select>
      {error ? <p role="alert" className="mt-1 text-xs font-medium text-danger">{error}</p> : null}
    </div>
  );
}
