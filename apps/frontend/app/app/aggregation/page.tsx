"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { catalogueService } from "@/services/catalogue";
import { aggregationService } from "@/services/aggregation";
import { organisationService } from "@/services/organisations";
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
  Commodity,
  CommodityGrade,
  MeasurementUnit,
  MyOrganisation,
} from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

const STATUS_OPTIONS = ["", "planned", "open", "closed", "cancelled"];

export default function AggregationPage() {
  const [orgs, setOrgs] = useState<MyOrganisation[] | null>(null);
  const [orgId, setOrgId] = useState("");
  const [batches, setBatches] = useState<AggregationBatch[] | null>(null);
  const [commodities, setCommodities] = useState<Commodity[]>([]);
  const [units, setUnits] = useState<MeasurementUnit[]>([]);
  const [grades, setGrades] = useState<CommodityGrade[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [statusFilter, setStatusFilter] = useState("");
  const [title, setTitle] = useState("");
  const [commodityId, setCommodityId] = useState("");
  const [unitId, setUnitId] = useState("");
  const [gradeId, setGradeId] = useState("");
  const [targetQuantity, setTargetQuantity] = useState("");
  const [collectionLocation, setCollectionLocation] = useState("");
  const [plannedDate, setPlannedDate] = useState("");

  const loadBatches = useCallback(async (id: string, status: string) => {
    if (!id) {
      setBatches([]);
      return;
    }
    try {
      setBatches(await aggregationService.list(id, { status: status || undefined }));
      setError(null);
    } catch (err) {
      setBatches(null);
      setError(err instanceof ApiError ? err.detail : "Could not load aggregation batches.");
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
        const [comms, us, gs] = await Promise.all([
          catalogueService.commodities(),
          catalogueService.units(),
          catalogueService.grades(),
        ]);
        if (!active) return;
        setCommodities(comms);
        setUnits(us);
        setGrades(gs);
        setCommodityId(comms[0]?.id ?? "");
        setUnitId(us.find((u) => u.code === "kg")?.id ?? us[0]?.id ?? "");
        if (initial) {
          if (!mine.find((o) => o.is_active)) {
            try {
              await organisationService.switchTo(initial);
            } catch {
              /* list call below surfaces membership errors */
            }
          }
          await loadBatches(initial, "");
        }
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.detail : "Could not load your organisations.");
      }
    })();
    return () => {
      active = false;
    };
  }, [loadBatches]);

  async function onOrgChange(nextId: string) {
    setOrgId(nextId);
    setBatches(null);
    try {
      await organisationService.switchTo(nextId);
    } catch {
      /* list call below surfaces membership errors */
    }
    await loadBatches(nextId, statusFilter);
  }

  async function onStatusChange(next: string) {
    setStatusFilter(next);
    await loadBatches(orgId, next);
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    if (!title.trim()) {
      setError("Batch title is required.");
      return;
    }
    if (targetQuantity) {
      const qty = Number(targetQuantity);
      if (Number.isNaN(qty) || qty <= 0) {
        setError("Target quantity must be greater than zero when provided.");
        return;
      }
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const created = await aggregationService.create(orgId, {
        title: title.trim(),
        commodity_id: commodityId,
        unit_id: unitId,
        grade_id: gradeId || null,
        target_quantity: targetQuantity || null,
        collection_location: collectionLocation.trim(),
        planned_date: plannedDate || null,
      });
      setTitle("");
      setTargetQuantity("");
      setCollectionLocation("");
      setPlannedDate("");
      setNotice(`Aggregation batch ${created.reference} created as planned.`);
      await loadBatches(orgId, statusFilter);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Aggregation batch could not be created.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Phase 3"
        title="Aggregation batches"
        description="Organisation-owned batches for organising produce collection from producers."
      />
      {error ? <Alert variant="error">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {!orgs ? (
        <LoadingState label="Loading your organisations..." />
      ) : orgs.length === 0 ? (
        <EmptyState
          title="No organisation memberships yet"
          description="Create an organisation or accept an invitation before aggregating produce."
          action={
            <Link href="/app/organisations">
              <Button>Create or join an organisation</Button>
            </Link>
          }
        />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <FormField id="agg-org" label="Organisation">
              <select id="agg-org" className={selectClass} value={orgId} onChange={(e) => void onOrgChange(e.target.value)}>
                {orgs.map((o) => (
                  <option key={o.id} value={o.id}>{o.name}</option>
                ))}
              </select>
            </FormField>
            <FormField id="agg-status-filter" label="Status">
              <select id="agg-status-filter" className={selectClass} value={statusFilter} onChange={(e) => void onStatusChange(e.target.value)}>
                {STATUS_OPTIONS.map((s) => (
                  <option key={s} value={s}>{s || "All statuses"}</option>
                ))}
              </select>
            </FormField>
          </div>

          {batches === null ? (
            <LoadingState label="Loading aggregation batches..." />
          ) : batches.length === 0 ? (
            <EmptyState title="No aggregation batches" description="Create your first aggregation batch below." />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {batches.map((b) => (
                <Card key={b.id} className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <h2 className="font-semibold text-ink">{b.title}</h2>
                    <Badge tone="forest">{b.reference}</Badge>
                  </div>
                  <p className="mt-1 text-sm capitalize text-inksoft">{b.status}</p>
                  <p className="mt-1 text-sm text-inksoft">
                    {b.commodity_name} · {b.quantity_collected} collected{b.target_quantity ? ` of ${b.target_quantity}` : ""} {b.unit_code ?? ""}
                  </p>
                  <div className="mt-4">
                    <Link href={`/app/aggregation/${b.id}?org=${orgId}`} className="text-sm font-medium text-field-dark hover:underline">Open batch</Link>
                  </div>
                </Card>
              ))}
            </div>
          )}

          <Card className="p-5">
            <h2 className="font-semibold text-ink">New aggregation batch</h2>
            <form onSubmit={onCreate} noValidate className="mt-4 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField id="agg-title" label="Title">
                  <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. January maize collection" />
                </FormField>
                <FormField id="agg-location" label="Collection location (optional)">
                  <Input value={collectionLocation} onChange={(e) => setCollectionLocation(e.target.value)} />
                </FormField>
                <FormField id="agg-commodity" label="Commodity">
                  <select id="agg-commodity" className={selectClass} value={commodityId} onChange={(e) => setCommodityId(e.target.value)}>
                    {commodities.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </FormField>
                <FormField id="agg-unit" label="Unit">
                  <select id="agg-unit" className={selectClass} value={unitId} onChange={(e) => setUnitId(e.target.value)}>
                    {units.map((u) => <option key={u.id} value={u.id}>{u.name} ({u.symbol})</option>)}
                  </select>
                </FormField>
                <FormField id="agg-grade" label="Grade (optional)">
                  <select id="agg-grade" className={selectClass} value={gradeId} onChange={(e) => setGradeId(e.target.value)}>
                    <option value="">Any grade</option>
                    {grades.map((g) => <option key={g.id} value={g.id}>{g.code} — {g.name}</option>)}
                  </select>
                </FormField>
                <FormField id="agg-target" label="Target quantity (optional)">
                  <Input inputMode="decimal" value={targetQuantity} onChange={(e) => setTargetQuantity(e.target.value)} />
                </FormField>
                <FormField id="agg-date" label="Planned date (optional)">
                  <Input type="date" value={plannedDate} onChange={(e) => setPlannedDate(e.target.value)} />
                </FormField>
              </div>
              <Button type="submit" loading={busy}>Create batch</Button>
            </form>
          </Card>
        </>
      )}
    </div>
  );
}
