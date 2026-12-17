"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { organisationService } from "@/services/organisations";
import type { MyOrganisation } from "@/lib/types";

/** Loads the signed-in user's organisations and activates the current one. */
export function useActiveOrganisation() {
  const [orgs, setOrgs] = useState<MyOrganisation[] | null>(null);
  const [orgId, setOrgId] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const mine = await organisationService.mine();
      setOrgs(mine);
      const initial = mine.find((o) => o.is_active)?.id ?? mine[0]?.id ?? "";
      setOrgId(initial);
      if (initial && !mine.find((o) => o.is_active)) {
        try {
          await organisationService.switchTo(initial);
        } catch {
          /* subsequent calls surface membership errors */
        }
      }
      setError(null);
    } catch (err) {
      setOrgs(null);
      setError(err instanceof ApiError ? err.detail : "Could not load your organisations.");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return { orgs, orgId, setOrgId, error, setError, reload: load };
}
