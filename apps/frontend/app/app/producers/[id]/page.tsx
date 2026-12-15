"use client";

import { Suspense, useCallback, useEffect, useState, type FormEvent } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { catalogueService } from "@/services/catalogue";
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
import type {
  Commodity,
  CommodityGrade,
  MeasurementUnit,
  Producer,
  ProductionLocation,
  ProductionRecord,
} from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

function ProducerDetail() {
  const params = useParams();
  const search = useSearchParams();
  const producerId = String(params.id ?? "");
  const orgId = search.get("org") ?? "";

  const [producer, setProducer] = useState<Producer | null>(null);
  const [locations, setLocations] = useState<ProductionLocation[]>([]);
  const [records, setRecords] = useState<ProductionRecord[]>([]);
  const [commodities, setCommodities] = useState<Commodity[]>([]);
  const [grades, setGrades] = useState<CommodityGrade[]>([]);
  const [units, setUnits] = useState<MeasurementUnit[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [commodityId, setCommodityId] = useState("");
  const [gradeId, setGradeId] = useState("");
  const [primary, setPrimary] = useState(false);
  const [locationName, setLocationName] = useState("");
  const [season, setSeason] = useState("");
  const [quantity, setQuantity] = useState("");
  const [unitId, setUnitId] = useState("");
  const [recordLocationId, setRecordLocationId] = useState("");

  const load = useCallback(async () => {
    if (!orgId) { setError("Missing organisation context. Open this profile from the producers list."); return; }
    try {
      const [p, locs, recs] = await Promise.all([
        producerService.get(orgId, producerId),
        producerService.locations(orgId, producerId),
        producerService.productionRecords(orgId, producerId),
      ]);
      setProducer(p); setLocations(locs); setRecords(recs); setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Could not load this producer.");
    }
  }, [orgId, producerId]);

  useEffect(() => {
    void load();
    (async () => {
      try {
        const [comms, gs, us] = await Promise.all([
          catalogueService.commodities(),
          catalogueService.grades(),
          catalogueService.units(),
        ]);
        setCommodities(comms); setGrades(gs); setUnits(us);
        setCommodityId((cur) => cur || comms[0]?.id || "");
        setUnitId((cur) => cur || us.find((u) => u.code === "kg")?.id || us[0]?.id || "");
      } catch { /* catalogue selects stay empty; backend errors surface on submit */ }
    })();
  }, [load]);

  async function run(action: () => Promise<unknown>, success: string): Promise<boolean> {
    setBusy(true); setError(null); setNotice(null);
    try {
      await action();
      setNotice(success);
      await load();
      return true;
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "The change could not be saved.");
      return false;
    } finally { setBusy(false); }
  }

  function onLinkCommodity(e: FormEvent) {
    e.preventDefault();
    void run(
      () => producerService.linkCommodity(orgId, producerId, { commodity_id: commodityId, grade_id: gradeId || null, is_primary: primary }),
      "Commodity linked to this producer.",
    );
  }

  async function onCreateLocation(e: FormEvent) {
    e.preventDefault();
    const saved = await run(
      () => producerService.createLocation(orgId, producerId, { name: locationName.trim(), region: "", district: "", latitude: null, longitude: null, size_hectares: null, notes: "" }),
      "Production location added.",
    );
    if (saved) setLocationName("");
  }

  function onCreateRecord(e: FormEvent) {
    e.preventDefault();
    void run(
      () => producerService.createProductionRecord(orgId, {
        producer_id: producerId, commodity_id: commodityId,
        location_id: recordLocationId || null, season: season.trim(),
        estimated_quantity: quantity, unit_id: unitId,
        planted_area_hectares: null, planting_date: null, expected_harvest_date: null, notes: "",
      }),
      "Production record created.",
    );
  }

  if (!orgId) return <Alert variant="error">Missing organisation context. Open this profile from the producers list.</Alert>;
  if (!producer && !error) return <LoadingState label="Loading producer..." />;

  return (
    <div className="space-y-6">
      {error ? <Alert variant="error">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {producer ? (
        <>
          <PageHeader
            eyebrow="Producer profile"
            title={producer.display_name}
            description={`${producer.kind} · ${producer.status} · ${producer.is_public_profile ? "Public profile" : "Private to this organisation"}`}
          />
          <Card className="p-5">
            <dl className="grid gap-3 text-sm sm:grid-cols-2">
              <div><dt className="text-muted">Contact person</dt><dd className="font-medium text-ink">{producer.contact_person || "Not recorded"}</dd></div>
              <div><dt className="text-muted">Phone</dt><dd className="font-medium text-ink">{producer.phone || "Not recorded"}</dd></div>
              <div><dt className="text-muted">Region</dt><dd className="font-medium text-ink">{producer.region || "Not recorded"}</dd></div>
              <div><dt className="text-muted">District</dt><dd className="font-medium text-ink">{producer.district || "Not recorded"}</dd></div>
            </dl>
            <div className="mt-4 flex flex-wrap gap-2">
              {producer.commodities.map((c) => (
                <Badge key={c.id} tone={c.is_primary ? "success" : "neutral"}>
                  {c.commodity_name}{c.grade_name ? ` · ${c.grade_name}` : ""}{c.is_primary ? " · primary" : ""}
                </Badge>
              ))}
            </div>
          </Card>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5">
              <h2 className="font-semibold text-ink">Link a commodity</h2>
              <form onSubmit={onLinkCommodity} className="mt-4 space-y-4">
                <FormField id="link-commodity" label="Commodity">
                  <select id="link-commodity" className={selectClass} value={commodityId} onChange={(e) => setCommodityId(e.target.value)}>
                    {commodities.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </FormField>
                <FormField id="link-grade" label="Grade (optional)">
                  <select id="link-grade" className={selectClass} value={gradeId} onChange={(e) => setGradeId(e.target.value)}>
                    <option value="">No grade</option>
                    {grades.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
                  </select>
                </FormField>
                <label className="flex items-center gap-2 text-sm text-inksoft">
                  <input type="checkbox" checked={primary} onChange={(e) => setPrimary(e.target.checked)} /> Primary commodity
                </label>
                <Button type="submit" loading={busy}>Link commodity</Button>
              </form>
            </Card>

            <Card className="p-5">
              <h2 className="font-semibold text-ink">Production locations</h2>
              {locations.length === 0 ? (
                <p className="mt-2 text-sm text-inksoft">No locations recorded yet.</p>
              ) : (
                <ul className="mt-3 space-y-2 text-sm text-inksoft">
                  {locations.map((l) => (
                    <li key={l.id} className="flex items-center justify-between gap-3">
                      <span><span className="font-medium text-ink">{l.name}</span>{l.size_hectares ? ` · ${l.size_hectares} ha` : ""}</span>
                      <Button variant="ghost" size="sm" loading={busy} onClick={() => void run(() => producerService.deleteLocation(orgId, producerId, l.id), "Location removed.")}>Remove</Button>
                    </li>
                  ))}
                </ul>
              )}
              <form onSubmit={onCreateLocation} className="mt-4 space-y-4">
                <FormField id="location-name" label="New location name">
                  <Input value={locationName} onChange={(e) => setLocationName(e.target.value)} />
                </FormField>
                <Button type="submit" variant="secondary" loading={busy}>Add location</Button>
              </form>
            </Card>
          </div>

          <Card className="p-5">
            <h2 className="font-semibold text-ink">Production records</h2>
            {records.length === 0 ? (
              <div className="mt-3"><EmptyState title="No production records yet" description="Record an estimated production season below." /></div>
            ) : (
              <ul className="mt-3 divide-y divide-line">
                {records.map((r) => (
                  <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                    <span className="text-inksoft">
                      <span className="font-medium text-ink">{r.season}</span> · {r.commodity_name} · {r.estimated_quantity} {r.unit_code}
                      {r.location_name ? ` · ${r.location_name}` : ""}
                    </span>
                    <Button variant="ghost" size="sm" loading={busy} onClick={() => void run(() => producerService.archiveProductionRecord(orgId, r.id), "Record archived.")}>Archive</Button>
                  </li>
                ))}
              </ul>
            )}
            <form onSubmit={onCreateRecord} className="mt-5 grid gap-4 sm:grid-cols-2">
              <FormField id="record-season" label="Season">
                <Input value={season} onChange={(e) => setSeason(e.target.value)} placeholder="e.g. 2026/27" />
              </FormField>
              <FormField id="record-location" label="Location (optional)">
                <select id="record-location" className={selectClass} value={recordLocationId} onChange={(e) => setRecordLocationId(e.target.value)}>
                  <option value="">No location</option>
                  {locations.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                </select>
              </FormField>
              <FormField id="record-quantity" label="Estimated quantity">
                <Input inputMode="decimal" value={quantity} onChange={(e) => setQuantity(e.target.value)} />
              </FormField>
              <FormField id="record-unit" label="Unit">
                <select id="record-unit" className={selectClass} value={unitId} onChange={(e) => setUnitId(e.target.value)}>
                  {units.map((u) => <option key={u.id} value={u.id}>{u.name} ({u.symbol})</option>)}
                </select>
              </FormField>
              <div className="sm:col-span-2">
                <Button type="submit" loading={busy}>Create production record</Button>
              </div>
            </form>
          </Card>
        </>
      ) : null}
    </div>
  );
}

export default function ProducerDetailPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading producer..." />}>
      <ProducerDetail />
    </Suspense>
  );
}
