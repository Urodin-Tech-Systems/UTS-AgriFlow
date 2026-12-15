"use client";

import Link from "next/link";
import { Suspense, useCallback, useEffect, useState, type FormEvent } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { catalogueService } from "@/services/catalogue";
import { aggregationService } from "@/services/aggregation";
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
  AggregationBatch,
  CollectionRecord,
  CommodityGrade,
  Producer,
  ProductionLocation,
} from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

const TRANSITIONS: Record<string, string[]> = {
  planned: ["open", "cancelled"],
  open: ["closed", "cancelled"],
};

function AggregationDetail() {
  const params = useParams();
  const search = useSearchParams();
  const batchId = String(params.id ?? "");
  const orgId = search.get("org") ?? "";

  const [batch, setBatch] = useState<AggregationBatch | null>(null);
  const [collections, setCollections] = useState<CollectionRecord[]>([]);
  const [producers, setProducers] = useState<Producer[]>([]);
  const [locations, setLocations] = useState<ProductionLocation[]>([]);
  const [grades, setGrades] = useState<CommodityGrade[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [producerId, setProducerId] = useState("");
  const [locationId, setLocationId] = useState("");
  const [quantity, setQuantity] = useState("");
  const [gradeId, setGradeId] = useState("");
  const [collectionDate, setCollectionDate] = useState("");
  const [outcome, setOutcome] = useState("accepted");

  const load = useCallback(async () => {
    if (!orgId) {
      setError("Missing organisation context. Open this batch from the aggregation list.");
      return;
    }
    try {
      const [b, cols, prods, gs] = await Promise.all([
        aggregationService.get(orgId, batchId),
        aggregationService.collections(orgId, batchId),
        producerService.list(orgId, { status: "active" }),
        catalogueService.grades(),
      ]);
      setBatch(b);
      setCollections(cols);
      setProducers(prods);
      setGrades(gs);
      setProducerId((cur) => cur || prods[0]?.id || "");
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Could not load this aggregation batch.");
    }
  }, [orgId, batchId]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!orgId || !producerId) {
      setLocations([]);
      return;
    }
    let active = true;
    producerService
      .locations(orgId, producerId)
      .then((locs) => {
        if (active) setLocations(locs);
      })
      .catch(() => {
        if (active) setLocations([]);
      });
    return () => {
      active = false;
    };
  }, [orgId, producerId]);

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

  const transitions = batch ? TRANSITIONS[batch.status] ?? [] : [];
  const canCollect = batch?.status === "open";

  async function onTransition(status: string) {
    if ((status === "closed" || status === "cancelled") && !window.confirm(`Mark this batch as ${status}? Collection will no longer be accepted.`)) {
      return;
    }
    await run(() => aggregationService.transition(orgId, batchId, status), `Batch marked ${status}.`);
  }

  async function onCreateCollection(e: FormEvent) {
    e.preventDefault();
    if (!batch) return;
    const qty = Number(quantity);
    if (!producerId || !quantity || Number.isNaN(qty) || qty <= 0) {
      setError("Producer and a quantity greater than zero are required.");
      return;
    }
    const saved = await run(
      () =>
        aggregationService.createCollection(orgId, batchId, {
          producer_id: producerId,
          production_location_id: locationId || null,
          commodity_id: batch.commodity_id,
          quantity,
          unit_id: batch.unit_id,
          grade_id: gradeId || null,
          collection_date: collectionDate,
          outcome,
        }),
      "Collection recorded.",
    );
    if (saved) {
      setQuantity("");
      setLocationId("");
    }
  }

  if (!orgId) return <Alert variant="error">Missing organisation context. Open this batch from the aggregation list.</Alert>;
  if (!batch && !error) return <LoadingState label="Loading aggregation batch..." />;

  return (
    <div className="space-y-6">
      <p className="text-sm">
        <Link href={`/app/aggregation?org=${orgId}`} className="font-medium text-field-dark hover:underline">
          Back to aggregation batches
        </Link>
      </p>
      {error ? <Alert variant="error">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {batch ? (
        <>
          <PageHeader
            eyebrow="Aggregation batch"
            title={batch.title}
            description={`${batch.reference} · ${batch.status} · ${batch.commodity_name ?? ""}${batch.collection_location ? ` · ${batch.collection_location}` : ""}`}
          />
          <Card className="p-5">
            <dl className="grid gap-3 text-sm sm:grid-cols-3">
              <div><dt className="text-muted">Collected</dt><dd className="font-medium text-ink">{batch.quantity_collected} {batch.unit_code ?? ""}</dd></div>
              <div><dt className="text-muted">Target</dt><dd className="font-medium text-ink">{batch.target_quantity ?? "Not set"}</dd></div>
              <div><dt className="text-muted">Planned date</dt><dd className="font-medium text-ink">{batch.planned_date ?? "Not set"}</dd></div>
            </dl>
            {transitions.length > 0 ? (
              <div className="mt-4 flex flex-wrap gap-2" aria-label="Lifecycle actions">
                {transitions.map((s) => (
                  <Button key={s} variant={s === "open" ? "primary" : "secondary"} size="sm" loading={busy} onClick={() => void onTransition(s)}>
                    Mark {s}
                  </Button>
                ))}
              </div>
            ) : null}
          </Card>

          <Card className="p-5">
            <h2 className="font-semibold text-ink">Collections</h2>
            {collections.length === 0 ? (
              <div className="mt-3"><EmptyState title="No collections recorded" description="Open the batch, then record collections from producers." /></div>
            ) : (
              <ul className="mt-3 divide-y divide-line">
                {collections.map((c) => (
                  <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm text-inksoft">
                    <span><span className="font-medium text-ink">{c.producer_name ?? "Producer"}</span> · {c.quantity} {c.unit_code ?? ""} · {c.outcome}{c.production_location_name ? ` · ${c.production_location_name}` : ""}{c.collection_date ? ` · ${c.collection_date}` : ""}</span>
                    <Badge tone={c.outcome === "accepted" ? "success" : "neutral"}>{c.outcome}</Badge>
                  </li>
                ))}
              </ul>
            )}
            <form onSubmit={onCreateCollection} className="mt-5 grid gap-4 sm:grid-cols-2">
              <FormField id="c-producer" label="Producer">
                <select id="c-producer" className={selectClass} value={producerId} onChange={(e) => { setProducerId(e.target.value); setLocationId(""); }}>
                  {producers.map((p) => <option key={p.id} value={p.id}>{p.display_name}</option>)}
                </select>
              </FormField>
              <FormField id="c-location" label="Production location (optional)">
                <select id="c-location" className={selectClass} value={locationId} onChange={(e) => setLocationId(e.target.value)}>
                  <option value="">No location</option>
                  {locations.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                </select>
              </FormField>
              <FormField id="c-quantity" label={`Quantity (${batch.unit_code ?? "unit"})`}>
                <Input inputMode="decimal" value={quantity} onChange={(e) => setQuantity(e.target.value)} />
              </FormField>
              <FormField id="c-grade" label="Grade (optional)">
                <select id="c-grade" className={selectClass} value={gradeId} onChange={(e) => setGradeId(e.target.value)}>
                  <option value="">No grade</option>
                  {grades.map((g) => <option key={g.id} value={g.id}>{g.code} — {g.name}</option>)}
                </select>
              </FormField>
              <FormField id="c-date" label="Collection date">
                <Input type="date" value={collectionDate} onChange={(e) => setCollectionDate(e.target.value)} />
              </FormField>
              <FormField id="c-outcome" label="Outcome">
                <select id="c-outcome" className={selectClass} value={outcome} onChange={(e) => setOutcome(e.target.value)}>
                  <option value="accepted">Accepted</option>
                  <option value="rejected">Rejected</option>
                </select>
              </FormField>
              <div className="sm:col-span-2">
                <Button type="submit" loading={busy} disabled={!canCollect}>Record collection</Button>
                {!canCollect ? <p className="mt-2 text-sm text-muted">Collections can only be recorded while the batch is open.</p> : null}
              </div>
            </form>
          </Card>
        </>
      ) : null}
    </div>
  );
}

export default function AggregationDetailPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading aggregation batch..." />}>
      <AggregationDetail />
    </Suspense>
  );
}
