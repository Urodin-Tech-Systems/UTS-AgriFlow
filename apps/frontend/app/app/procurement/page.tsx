"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { catalogueService } from "@/services/catalogue";
import { organisationService } from "@/services/organisations";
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
  Commodity,
  CommodityGrade,
  MeasurementUnit,
  MyOrganisation,
  ProcurementRequirement,
} from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

const STATUS_OPTIONS = ["", "draft", "open", "partially_fulfilled", "fulfilled", "cancelled", "expired"];

interface LineDraft {
  commodity_id: string;
  quantity: string;
  unit_id: string;
  grade_id: string;
}

export default function ProcurementPage() {
  const [orgs, setOrgs] = useState<MyOrganisation[] | null>(null);
  const [orgId, setOrgId] = useState("");
  const [requirements, setRequirements] = useState<ProcurementRequirement[] | null>(null);
  const [commodities, setCommodities] = useState<Commodity[]>([]);
  const [units, setUnits] = useState<MeasurementUnit[]>([]);
  const [grades, setGrades] = useState<CommodityGrade[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [statusFilter, setStatusFilter] = useState("");
  const [title, setTitle] = useState("");
  const [requiredBy, setRequiredBy] = useState("");
  const [deliveryLocation, setDeliveryLocation] = useState("");
  const [deliveryDistrict, setDeliveryDistrict] = useState("");
  const [lines, setLines] = useState<LineDraft[]>([
    { commodity_id: "", quantity: "", unit_id: "", grade_id: "" },
  ]);

  const loadRequirements = useCallback(
    async (id: string, status: string) => {
      if (!id) {
        setRequirements([]);
        return;
      }
      try {
        setRequirements(await procurementService.list(id, { status: status || undefined }));
        setError(null);
      } catch (err) {
        setRequirements(null);
        setError(err instanceof ApiError ? err.detail : "Could not load procurement requirements.");
      }
    },
    [],
  );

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
        const kg = us.find((u) => u.code === "kg")?.id ?? us[0]?.id ?? "";
        setLines((cur) => cur.map((l, i) => (i === 0 ? { ...l, commodity_id: comms[0]?.id ?? "", unit_id: l.unit_id || kg } : l)));
        if (initial) {
          if (!mine.find((o) => o.is_active)) {
            try {
              await organisationService.switchTo(initial);
            } catch {
              /* list call below surfaces membership errors */
            }
          }
          await loadRequirements(initial, "");
        }
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.detail : "Could not load your organisations.");
      }
    })();
    return () => {
      active = false;
    };
  }, [loadRequirements]);

  async function onOrgChange(nextId: string) {
    setOrgId(nextId);
    setRequirements(null);
    try {
      await organisationService.switchTo(nextId);
    } catch {
      /* list call below surfaces membership errors */
    }
    await loadRequirements(nextId, statusFilter);
  }

  async function onStatusChange(next: string) {
    setStatusFilter(next);
    await loadRequirements(orgId, next);
  }

  function updateLine(index: number, patch: Partial<LineDraft>) {
    setLines((cur) => cur.map((l, i) => (i === index ? { ...l, ...patch } : l)));
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    if (!title.trim()) {
      setError("Requirement title is required.");
      return;
    }
    for (const line of lines) {
      const qty = Number(line.quantity);
      if (!line.commodity_id || !line.unit_id || !line.quantity || Number.isNaN(qty) || qty <= 0) {
        setError("Each line needs a commodity, a unit and a quantity greater than zero.");
        return;
      }
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const created = await procurementService.create(orgId, {
        title: title.trim(),
        required_by_date: requiredBy || null,
        delivery_location: deliveryLocation.trim(),
        delivery_district: deliveryDistrict.trim(),
        lines: lines.map((l) => ({
          commodity_id: l.commodity_id,
          grade_id: l.grade_id || null,
          quantity_required: l.quantity,
          unit_id: l.unit_id,
        })),
      });
      setTitle("");
      setRequiredBy("");
      setDeliveryLocation("");
      setDeliveryDistrict("");
      setNotice(`Requirement ${created.reference} created as a draft.`);
      await loadRequirements(orgId, statusFilter);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Requirement could not be created.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Phase 3"
        title="Procurement requirements"
        description="Organisation-private purchasing requirements. Open a requirement to record sourcing progress and deliveries against it."
      />
      {error ? <Alert variant="error">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}
      {!orgs ? (
        <LoadingState label="Loading your organisations..." />
      ) : orgs.length === 0 ? (
        <EmptyState
          title="No organisation memberships yet"
          description="Create an organisation or accept an invitation before recording procurement."
          action={
            <Link href="/app/organisations">
              <Button>Create or join an organisation</Button>
            </Link>
          }
        />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <FormField id="proc-org" label="Organisation">
              <select id="proc-org" className={selectClass} value={orgId} onChange={(e) => void onOrgChange(e.target.value)}>
                {orgs.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.name}
                  </option>
                ))}
              </select>
            </FormField>
            <FormField id="proc-status-filter" label="Status">
              <select id="proc-status-filter" className={selectClass} value={statusFilter} onChange={(e) => void onStatusChange(e.target.value)}>
                {STATUS_OPTIONS.map((s) => (
                  <option key={s} value={s}>
                    {s ? s.replace(/_/g, " ") : "All statuses"}
                  </option>
                ))}
              </select>
            </FormField>
          </div>

          {requirements === null ? (
            <LoadingState label="Loading requirements..." />
          ) : requirements.length === 0 ? (
            <EmptyState title="No procurement requirements" description="Create your first requirement below." />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {requirements.map((r) => (
                <Card key={r.id} className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <h2 className="font-semibold text-ink">{r.title}</h2>
                    <Badge tone="forest">{r.reference}</Badge>
                  </div>
                  <p className="mt-1 text-sm capitalize text-inksoft">{r.status.replace(/_/g, " ")}</p>
                  <p className="mt-1 text-sm text-inksoft">
                    {r.lines.map((l) => `${l.commodity_name} ${l.quantity_delivered}/${l.quantity_required} ${l.unit_code}`).join(" · ")}
                  </p>
                  <div className="mt-4">
                    <Link href={`/app/procurement/${r.id}?org=${orgId}`} className="text-sm font-medium text-field-dark hover:underline">
                      Open requirement
                    </Link>
                  </div>
                </Card>
              ))}
            </div>
          )}

          <Card className="p-5">
            <h2 className="font-semibold text-ink">New procurement requirement</h2>
            <form onSubmit={onCreate} noValidate className="mt-4 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField id="proc-title" label="Title">
                  <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Maize purchase for January" />
                </FormField>
                <FormField id="proc-required-by" label="Required by (optional)">
                  <Input type="date" value={requiredBy} onChange={(e) => setRequiredBy(e.target.value)} />
                </FormField>
                <FormField id="proc-delivery-location" label="Delivery location (optional)">
                  <Input value={deliveryLocation} onChange={(e) => setDeliveryLocation(e.target.value)} />
                </FormField>
                <FormField id="proc-delivery-district" label="Delivery district (optional)">
                  <Input value={deliveryDistrict} onChange={(e) => setDeliveryDistrict(e.target.value)} />
                </FormField>
              </div>
              {lines.map((line, index) => (
                <div key={index} className="grid gap-4 rounded-lg border border-line p-4 sm:grid-cols-4">
                  <FormField id={`line-commodity-${index}`} label="Commodity">
                    <select id={`line-commodity-${index}`} className={selectClass} value={line.commodity_id} onChange={(e) => updateLine(index, { commodity_id: e.target.value })}>
                      {commodities.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.name}
                        </option>
                      ))}
                    </select>
                  </FormField>
                  <FormField id={`line-quantity-${index}`} label="Quantity required">
                    <Input inputMode="decimal" value={line.quantity} onChange={(e) => updateLine(index, { quantity: e.target.value })} />
                  </FormField>
                  <FormField id={`line-unit-${index}`} label="Unit">
                    <select id={`line-unit-${index}`} className={selectClass} value={line.unit_id} onChange={(e) => updateLine(index, { unit_id: e.target.value })}>
                      {units.map((u) => (
                        <option key={u.id} value={u.id}>
                          {u.name} ({u.symbol})
                        </option>
                      ))}
                    </select>
                  </FormField>
                  <FormField id={`line-grade-${index}`} label="Grade (optional)">
                    <select id={`line-grade-${index}`} className={selectClass} value={line.grade_id} onChange={(e) => updateLine(index, { grade_id: e.target.value })}>
                      <option value="">Any grade</option>
                      {grades.map((g) => (
                        <option key={g.id} value={g.id}>
                          {g.code} — {g.name}
                        </option>
                      ))}
                    </select>
                  </FormField>
                </div>
              ))}
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => setLines((cur) => [...cur, { commodity_id: commodities[0]?.id ?? "", quantity: "", unit_id: units[0]?.id ?? "", grade_id: "" }])}
                >
                  Add line
                </Button>
                <Button type="submit" loading={busy}>
                  Create requirement
                </Button>
              </div>
            </form>
          </Card>
        </>
      )}
    </div>
  );
}
