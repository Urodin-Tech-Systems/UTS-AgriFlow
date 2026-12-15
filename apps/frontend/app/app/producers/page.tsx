"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { organisationService } from "@/services/organisations";
import { producerService } from "@/services/producers";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { EmptyState } from "@/components/ui/EmptyState";
import { LoadingState } from "@/components/ui/LoadingState";
import { ApiError } from "@/lib/api";
import type { MyOrganisation, Producer, ProducerKind } from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

export default function ProducersPage() {
  const [orgs, setOrgs] = useState<MyOrganisation[] | null>(null);
  const [orgId, setOrgId] = useState("");
  const [producers, setProducers] = useState<Producer[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [displayName, setDisplayName] = useState("");
  const [kind, setKind] = useState<ProducerKind>("producer");
  const [contactPerson, setContactPerson] = useState("");
  const [phone, setPhone] = useState("");
  const [region, setRegion] = useState("");
  const [district, setDistrict] = useState("");

  const loadProducers = useCallback(async (id: string) => {
    if (!id) { setProducers([]); return; }
    try {
      setProducers(await producerService.list(id, { status: "active" }));
      setError(null);
    } catch (err) {
      setProducers(null);
      setError(err instanceof ApiError ? err.detail : "Could not load producers.");
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const mine = await organisationService.mine();
        if (!active) return;
        setOrgs(mine);
        const initial = mine.find((o) => o.is_active)?.id ?? mine[0]?.id ?? "";
        setOrgId(initial);
        if (initial) {
          if (!mine.find((o) => o.is_active)) {
            try { await organisationService.switchTo(initial); } catch { /* list call below surfaces membership errors */ }
          }
          await loadProducers(initial);
        }
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.detail : "Could not load your organisations.");
      }
    })();
    return () => { active = false; };
  }, [loadProducers]);

  async function onOrgChange(nextId: string) {
    setOrgId(nextId);
    setProducers(null);
    try { await organisationService.switchTo(nextId); } catch { /* list call below surfaces membership errors */ }
    await loadProducers(nextId);
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    if (!displayName.trim()) { setError("Display name is required."); return; }
    setBusy(true); setError(null); setNotice(null);
    try {
      await producerService.create(orgId, {
        kind, display_name: displayName.trim(), contact_person: contactPerson.trim(),
        phone: phone.trim(), email: "", region: region.trim(), district: district.trim(),
        address_line: "", is_public_profile: false, notes: "",
      });
      setDisplayName(""); setContactPerson(""); setPhone(""); setRegion(""); setDistrict("");
      setNotice("Producer profile created. It is private to your organisation by default.");
      await loadProducers(orgId);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Producer could not be created.");
    } finally { setBusy(false); }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Phase 2"
        title="Producers and suppliers"
        description="Organisation-owned profiles. Records are private to an organisation unless explicitly published later; the backend enforces membership and permissions on every request."
      />
      {error ? <Alert variant="error">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {!orgs ? <LoadingState label="Loading your organisations..." /> : orgs.length === 0 ? (
        <EmptyState
          title="No organisation memberships yet"
          description="Create an organisation or accept an invitation before adding producers."
          action={<Link href="/app/organisations"><Button>Create or join an organisation</Button></Link>}
        />
      ) : (
        <>
          <FormField id="producer-org" label="Organisation">
            <select id="producer-org" className={selectClass} value={orgId} onChange={(e) => void onOrgChange(e.target.value)}>
              {orgs.map((o) => (
                <option key={o.id} value={o.id}>{o.name}</option>
              ))}
            </select>
          </FormField>

          {producers === null ? <LoadingState label="Loading producers..." /> : producers.length === 0 ? (
            <EmptyState title="No producer profiles yet" description="Add your first producer or supplier profile below." />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {producers.map((p) => (
                <Card key={p.id} className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <h2 className="font-semibold text-ink">{p.display_name}</h2>
                    <Badge tone={p.is_public_profile ? "success" : "neutral"}>{p.is_public_profile ? "Public" : "Private"}</Badge>
                  </div>
                  <p className="mt-1 text-sm capitalize text-inksoft">{p.kind} · {p.status}</p>
                  <p className="mt-1 text-sm text-inksoft">{[p.region, p.district].filter(Boolean).join(", ") || "Location not recorded"}</p>
                  <p className="mt-2 text-sm text-inksoft">
                    {p.commodities.length ? `Commodities: ${p.commodities.map((c) => c.commodity_code).join(", ")}` : "No commodities linked yet"}
                  </p>
                  <div className="mt-4">
                    <Link href={`/app/producers/${p.id}?org=${orgId}`} className="text-sm font-medium text-field-dark hover:underline">
                      Open profile
                    </Link>
                  </div>
                </Card>
              ))}
            </div>
          )}

          <Card className="p-5">
            <h2 className="font-semibold text-ink">Add a producer or supplier</h2>
            <form onSubmit={onCreate} noValidate className="mt-4 grid gap-4 sm:grid-cols-2">
              <FormField id="producer-name" label="Display name">
                <Input value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
              </FormField>
              <FormField id="producer-kind" label="Type">
                <select id="producer-kind" className={selectClass} value={kind} onChange={(e) => setKind(e.target.value as ProducerKind)}>
                  <option value="producer">Producer</option>
                  <option value="supplier">Supplier</option>
                  <option value="both">Producer and supplier</option>
                </select>
              </FormField>
              <FormField id="producer-contact" label="Contact person (optional)">
                <Input value={contactPerson} onChange={(e) => setContactPerson(e.target.value)} />
              </FormField>
              <FormField id="producer-phone" label="Phone (optional)">
                <Input value={phone} onChange={(e) => setPhone(e.target.value)} />
              </FormField>
              <FormField id="producer-region" label="Region (optional)">
                <Input value={region} onChange={(e) => setRegion(e.target.value)} />
              </FormField>
              <FormField id="producer-district" label="District (optional)">
                <Input value={district} onChange={(e) => setDistrict(e.target.value)} />
              </FormField>
              <div className="sm:col-span-2">
                <Button type="submit" loading={busy}>Create profile</Button>
              </div>
            </form>
          </Card>
        </>
      )}
    </div>
  );
}
