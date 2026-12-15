"use client";

import Link from "next/link";
import { Suspense, useCallback, useEffect, useState, type FormEvent } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { catalogueService } from "@/services/catalogue";
import { aggregationService } from "@/services/aggregation";
import { producerService } from "@/services/producers";
import { procurementService } from "@/services/procurement";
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
  AggregationBatch,
  CommodityGrade,
  DeliveryRecord,
  Producer,
  ProcurementRequirement,
  ProductionLocation,
  SourcingRecord,
} from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

const TRANSITIONS: Record<string, string[]> = {
  draft: ["open", "cancelled", "expired"],
  open: ["cancelled", "expired"],
  partially_fulfilled: ["cancelled", "expired"],
};

function ProcurementDetail() {
  const params = useParams();
  const search = useSearchParams();
  const requirementId = String(params.id ?? "");
  const orgId = search.get("org") ?? "";

  const [requirement, setRequirement] = useState<ProcurementRequirement | null>(null);
  const [sourcing, setSourcing] = useState<SourcingRecord[]>([]);
  const [deliveries, setDeliveries] = useState<DeliveryRecord[]>([]);
  const [producers, setProducers] = useState<Producer[]>([]);
  const [locations, setLocations] = useState<ProductionLocation[]>([]);
  const [grades, setGrades] = useState<CommodityGrade[]>([]);
  const [batches, setBatches] = useState<AggregationBatch[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [sLineId, setSLineId] = useState("");
  const [sProducerId, setSProducerId] = useState("");
  const [sLocationId, setSLocationId] = useState("");
  const [sQuantity, setSQuantity] = useState("");
  const [sGradeId, setSGradeId] = useState("");
  const [sDate, setSDate] = useState("");
  const [sStatus, setSStatus] = useState("planned");

  const [dLineId, setDLineId] = useState("");
  const [dQuantity, setDQuantity] = useState("");
  const [dDate, setDDate] = useState("");
  const [dLocation, setDLocation] = useState("");
  const [dOutcome, setDOutcome] = useState("received");
  const [dBatchId, setDBatchId] = useState("");

  const load = useCallback(async () => {
    if (!orgId) {
      setError("Missing organisation context. Open this requirement from the procurement list.");
      return;
    }
    try {
      const [req, src, dels, prods, gs, bts] = await Promise.all([
        procurementService.get(orgId, requirementId),
        procurementService.sourcing(orgId, requirementId),
        procurementService.deliveries(orgId, requirementId),
        producerService.list(orgId, { status: "active" }),
        catalogueService.grades(),
        aggregationService.list(orgId),
      ]);
      setRequirement(req);
      setSourcing(src);
      setDeliveries(dels);
      setProducers(prods);
      setGrades(gs);
      setBatches(bts);
      setSLineId((cur) => cur || req.lines[0]?.id || "");
      setDLineId((cur) => cur || req.lines[0]?.id || "");
      setSProducerId((cur) => cur || prods[0]?.id || "");
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Could not load this requirement.");
    }
  }, [orgId, requirementId]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!orgId || !sProducerId) {
      setLocations([]);
      return;
    }
    let active = true;
    producerService
      .locations(orgId, sProducerId)
      .then((locs) => {
        if (active) setLocations(locs);
      })
      .catch(() => {
        if (active) setLocations([]);
      });
    return () => {
      active = false;
    };
  }, [orgId, sProducerId]);

  async function run(action: () => Promise<unknown>, success: string): Promise<boolean> {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await action();
      setNotice(success);
      await load();
      return true;
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "The change could not be saved.");
      return false;
    } finally {
      setBusy(false);
    }
  }

  const transitions = requirement ? TRANSITIONS[requirement.status] ?? [] : [];
  const canRecord = requirement?.status === "open" || requirement?.status === "partially_fulfilled";

  async function onTransition(status: string) {
    if ((status === "cancelled" || status === "expired") && !window.confirm(`Mark this requirement as ${status.replace(/_/g, " ")}? This cannot be undone by editing status.`)) {
      return;
    }
    await run(() => procurementService.transition(orgId, requirementId, status), `Requirement marked ${status.replace(/_/g, " ")}.`);
  }

  async function onCreateSourcing(e: FormEvent) {
    e.preventDefault();
    const line = requirement?.lines.find((l) => l.id === sLineId);
    if (!line) {
      setError("Select a requirement line.");
      return;
    }
    const qty = Number(sQuantity);
    if (!sProducerId || !sQuantity || Number.isNaN(qty) || qty <= 0) {
      setError("Producer and a quantity greater than zero are required.");
      return;
    }
    const saved = await run(
      () =>
        procurementService.createSourcing(orgId, requirementId, {
          requirement_line_id: line.id,
          producer_id: sProducerId,
          production_location_id: sLocationId || null,
          quantity: sQuantity,
          unit_id: line.unit_id,
          grade_id: sGradeId || null,
          sourced_date: sDate,
          status: sStatus,
        }),
      "Sourcing record created.",
    );
    if (saved) {
      setSQuantity("");
      setSLocationId("");
    }
  }

  async function onCreateDelivery(e: FormEvent) {
    e.preventDefault();
    const line = requirement?.lines.find((l) => l.id === dLineId);
    if (!line) {
      setError("Select a requirement line.");
      return;
    }
    const qty = Number(dQuantity);
    if (!dQuantity || Number.isNaN(qty) || qty <= 0) {
      setError("Quantity must be greater than zero.");
      return;
    }
    const saved = await run(
      () =>
        procurementService.createDelivery(orgId, requirementId, {
          requirement_line_id: line.id,
          aggregation_batch_id: dBatchId || null,
          quantity: dQuantity,
          unit_id: line.unit_id,
          delivery_date: dDate,
          delivery_location: dLocation.trim(),
          outcome: dOutcome,
        }),
      "Delivery record created.",
    );
    if (saved) {
      setDQuantity("");
      setDLocation("");
    }
  }

  if (!orgId) return <Alert variant="error">Missing organisation context. Open this requirement from the procurement list.</Alert>;
  if (!requirement && !error) return <LoadingState label="Loading requirement..." />;

  return (
    <div className="space-y-6">
      <p className="text-sm">
        <Link href={`/app/procurement?org=${orgId}`} className="font-medium text-field-dark hover:underline">
          Back to procurement requirements
        </Link>
      </p>
      {error ? <Alert variant="error">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {requirement ? (
        <>
          <PageHeader
            eyebrow="Procurement requirement"
            title={requirement.title}
            description={`${requirement.reference} · ${requirement.status.replace(/_/g, " ")}${requirement.required_by_date ? ` · required by ${requirement.required_by_date}` : ""}`}
          />
          <Card className="p-5">
            <h2 className="font-semibold text-ink">Lines and fulfilment</h2>
            <ul className="mt-3 divide-y divide-line text-sm text-inksoft">
              {requirement.lines.map((l) => (
                <li key={l.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <span className="font-medium text-ink">{l.commodity_name}{l.grade_name ? ` · ${l.grade_name}` : ""}</span>
                  <span>{l.quantity_delivered} delivered of {l.quantity_required} {l.unit_code} · {l.quantity_remaining} remaining</span>
                </li>
              ))}
            </ul>
            {transitions.length > 0 ? (
              <div className="mt-4 flex flex-wrap gap-2" aria-label="Lifecycle actions">
                {transitions.map((s) => (
                  <Button key={s} variant={s === "open" ? "primary" : "secondary"} size="sm" loading={busy} onClick={() => void onTransition(s)}>
                    Mark {s.replace(/_/g, " ")}
                  </Button>
                ))}
              </div>
            ) : null}
          </Card>

          <Card className="p-5">
            <h2 className="font-semibold text-ink">Sourcing records</h2>
            {sourcing.length === 0 ? (
              <div className="mt-3"><EmptyState title="No sourcing records yet" description="Record progress against a line once the requirement is open." /></div>
            ) : (
              <ul className="mt-3 divide-y divide-line">
                {sourcing.map((r) => (
                  <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                    <span className="text-inksoft">
                      <span className="font-medium text-ink">{r.producer_name ?? "Producer"}</span> · {r.quantity} {r.unit_code ?? ""} · {r.status}
                      {r.production_location_name ? ` · ${r.production_location_name}` : ""}
                      {r.sourced_date ? ` · ${r.sourced_date}` : ""}
                    </span>
                    {r.status === "planned" ? (
                      <Button variant="ghost" size="sm" loading={busy} onClick={() => void run(() => procurementService.updateSourcing(orgId, r.id, { status: "committed" }), "Sourcing marked committed.")}>Mark committed</Button>
                    ) : r.status === "committed" ? (
                      <Button variant="ghost" size="sm" loading={busy} onClick={() => void run(() => procurementService.updateSourcing(orgId, r.id, { status: "received" }), "Sourcing marked received.")}>Mark received</Button>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
            <form onSubmit={onCreateSourcing} className="mt-5 grid gap-4 sm:grid-cols-2">
              <FormField id="s-line" label="Requirement line">
                <select id="s-line" className={selectClass} value={sLineId} onChange={(e) => setSLineId(e.target.value)}>
                  {requirement.lines.map((l) => <option key={l.id} value={l.id}>{l.commodity_name} ({l.unit_code})</option>)}
                </select>
              </FormField>
              <FormField id="s-producer" label="Producer">
                <select id="s-producer" className={selectClass} value={sProducerId} onChange={(e) => { setSProducerId(e.target.value); setSLocationId(""); }}>
                  {producers.map((p) => <option key={p.id} value={p.id}>{p.display_name}</option>)}
                </select>
              </FormField>
              <FormField id="s-location" label="Production location (optional)">
                <select id="s-location" className={selectClass} value={sLocationId} onChange={(e) => setSLocationId(e.target.value)}>
                  <option value="">No location</option>
                  {locations.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                </select>
              </FormField>
              <FormField id="s-quantity" label="Quantity">
                <Input inputMode="decimal" value={sQuantity} onChange={(e) => setSQuantity(e.target.value)} />
              </FormField>
              <FormField id="s-grade" label="Grade (optional)">
                <select id="s-grade" className={selectClass} value={sGradeId} onChange={(e) => setSGradeId(e.target.value)}>
                  <option value="">No grade</option>
                  {grades.map((g) => <option key={g.id} value={g.id}>{g.code} — {g.name}</option>)}
                </select>
              </FormField>
              <FormField id="s-date" label="Sourced date">
                <Input type="date" value={sDate} onChange={(e) => setSDate(e.target.value)} />
              </FormField>
              <FormField id="s-status" label="Status">
                <select id="s-status" className={selectClass} value={sStatus} onChange={(e) => setSStatus(e.target.value)}>
                  <option value="planned">Planned</option>
                  <option value="committed">Committed</option>
                  <option value="received">Received</option>
                </select>
              </FormField>
              <div className="sm:col-span-2">
                <Button type="submit" loading={busy} disabled={!canRecord}>Record sourcing</Button>
                {!canRecord ? <p className="mt-2 text-sm text-muted">Sourcing can only be recorded while the requirement is open or partially fulfilled.</p> : null}
              </div>
            </form>
          </Card>

          <Card className="p-5">
            <h2 className="font-semibold text-ink">Deliveries</h2>
            {deliveries.length === 0 ? (
              <div className="mt-3"><EmptyState title="No deliveries recorded" description="Received deliveries update requirement fulfilment automatically." /></div>
            ) : (
              <ul className="mt-3 divide-y divide-line">
                {deliveries.map((d) => (
                  <li key={d.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm text-inksoft">
                    <span><span className="font-medium text-ink">{d.quantity} {d.unit_code ?? ""}</span> · {d.outcome}{d.delivery_date ? ` · ${d.delivery_date}` : ""}{d.delivery_location ? ` · ${d.delivery_location}` : ""}{d.aggregation_batch_reference ? ` · batch ${d.aggregation_batch_reference}` : ""}</span>
                    <Badge tone={d.outcome === "received" ? "success" : "neutral"}>{d.outcome}</Badge>
                  </li>
                ))}
              </ul>
            )}
            <form onSubmit={onCreateDelivery} className="mt-5 grid gap-4 sm:grid-cols-2">
              <FormField id="d-line" label="Requirement line">
                <select id="d-line" className={selectClass} value={dLineId} onChange={(e) => setDLineId(e.target.value)}>
                  {requirement.lines.map((l) => <option key={l.id} value={l.id}>{l.commodity_name} ({l.unit_code})</option>)}
                </select>
              </FormField>
              <FormField id="d-batch" label="Aggregation batch (optional)">
                <select id="d-batch" className={selectClass} value={dBatchId} onChange={(e) => setDBatchId(e.target.value)}>
                  <option value="">No batch</option>
                  {batches.map((b) => <option key={b.id} value={b.id}>{b.reference} — {b.title}</option>)}
                </select>
              </FormField>
              <FormField id="d-quantity" label="Quantity delivered">
                <Input inputMode="decimal" value={dQuantity} onChange={(e) => setDQuantity(e.target.value)} />
              </FormField>
              <FormField id="d-outcome" label="Outcome">
                <select id="d-outcome" className={selectClass} value={dOutcome} onChange={(e) => setDOutcome(e.target.value)}>
                  <option value="received">Received</option>
                  <option value="rejected">Rejected</option>
                </select>
              </FormField>
              <FormField id="d-date" label="Delivery date">
                <Input type="date" value={dDate} onChange={(e) => setDDate(e.target.value)} />
              </FormField>
              <FormField id="d-location" label="Delivery location">
                <Input value={dLocation} onChange={(e) => setDLocation(e.target.value)} />
              </FormField>
              <div className="sm:col-span-2">
                <Button type="submit" loading={busy} disabled={!canRecord}>Record delivery</Button>
              </div>
            </form>
          </Card>
        </>
      ) : null}
    </div>
  );
}

export default function ProcurementDetailPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading requirement..." />}>
      <ProcurementDetail />
    </Suspense>
  );
}
