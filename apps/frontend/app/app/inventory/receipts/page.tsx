"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { warehousingService } from "@/services/warehousing";
import { organisationService } from "@/services/organisations";
import { useActiveOrganisation } from "@/lib/useOrganisation";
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
import type { EligibleSource, StockReceipt, StorageLocation } from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

function errText(err: unknown, fallback: string) {
  return err instanceof ApiError ? err.detail : fallback;
}

export default function ReceiptsPage() {
  const { orgs, orgId, setOrgId } = useActiveOrganisation();
  const [sources, setSources] = useState<EligibleSource[] | null>(null);
  const [receipts, setReceipts] = useState<StockReceipt[] | null>(null);
  const [locations, setLocations] = useState<StorageLocation[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [sourceKey, setSourceKey] = useState("");
  const [locationId, setLocationId] = useState("");
  const [quantity, setQuantity] = useState("");
  const [date, setDate] = useState("");

  const loadAll = useCallback(async (id: string) => {
    if (!id) return;
    try {
      const [src, recs, whs] = await Promise.all([
        warehousingService.eligibleSources(id),
        warehousingService.receipts(id),
        warehousingService.warehouses(id),
      ]);
      setSources(src);
      setReceipts(recs);
      const locLists = await Promise.all(whs.map((w) => warehousingService.locations(id, w.id)));
      const flat = locLists.flat().filter((l) => l.status === "active");
      setLocations(flat);
      setLocationId((prev) => prev || flat[0]?.id || "");
      setError(null);
    } catch (err) {
      setSources(null);
      setReceipts(null);
      setError(errText(err, "Could not load receipt sources."));
    }
  }, []);

  useEffect(() => {
    if (orgId) void loadAll(orgId);
  }, [orgId, loadAll]);

  async function onOrgChange(nextId: string) {
    setOrgId(nextId);
    setSources(null);
    setReceipts(null);
    try {
      await organisationService.switchTo(nextId);
    } catch {
      /* list call surfaces membership errors */
    }
    await loadAll(nextId);
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    const source = sources?.find((s) => `${s.source_type}:${s.source_id}` === sourceKey);
    if (!source) {
      setError("Select an eligible source first.");
      return;
    }
    if (!locationId) {
      setError("Select a storage location.");
      return;
    }
    const qty = Number(quantity);
    if (Number.isNaN(qty) || qty <= 0) {
      setError("Quantity must be greater than zero.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await warehousingService.createReceipt(orgId, {
        source_collection_id: source.source_collection_id,
        source_delivery_id: source.source_delivery_id,
        location_id: locationId,
        quantity,
        receipt_date: date || undefined,
      });
      setQuantity("");
      setDate("");
      setNotice("Stock received.");
      await loadAll(orgId);
    } catch (err) {
      setError(errText(err, "Could not receive stock."));
    } finally {
      setBusy(false);
    }
  }

  async function onReverse(receipt: StockReceipt) {
    const reason = window.prompt(`Reversal reason for receipt ${receipt.reference} (required):`);
    if (!reason || !reason.trim()) return;
    if (!window.confirm(`Reverse receipt ${receipt.reference}? This posts compensating movements and cannot be edited.`)) return;
    setError(null);
    try {
      await warehousingService.reverseReceipt(orgId, receipt.id, reason.trim());
      setNotice(`Receipt ${receipt.reference} reversed.`);
      await loadAll(orgId);
    } catch (err) {
      setError(errText(err, "Receipt reversal was rejected."));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Inventory & warehousing"
        title="Stock receipts"
        description="Receive accepted aggregation collections or received deliveries into a storage location. Batch-linked deliveries are received through collections."
      />
      {orgs && orgs.length > 1 ? (
        <FormField id="org" label="Organisation">
          <select className={selectClass} value={orgId} onChange={(e) => void onOrgChange(e.target.value)}>
            {orgs.map((o) => (
              <option key={o.id} value={o.id}>{o.name}</option>
            ))}
          </select>
        </FormField>
      ) : null}
      {error ? <Alert variant="error" title="Something went wrong">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Receive stock</h2>
        {sources === null ? (
          <LoadingState label="Loading eligible sources…" />
        ) : (
          <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => void onCreate(e)}>
            <FormField id="source" label="Eligible source" hint="Remaining quantity is net of receipts already posted.">
              <select className={selectClass} value={sourceKey} onChange={(e) => setSourceKey(e.target.value)} required>
                <option value="">Select a source…</option>
                {sources.map((s) => (
                  <option key={`${s.source_type}:${s.source_id}`} value={`${s.source_type}:${s.source_id}`}>
                    {s.commodity_code} — remaining {s.remaining_quantity} {s.unit_code} ({s.source_type})
                    {s.batch_reference ? ` · batch ${s.batch_reference}` : ""}
                    {s.producer_name ? ` · ${s.producer_name}` : ""}
                  </option>
                ))}
              </select>
            </FormField>
            <FormField id="location" label="Storage location">
              <select className={selectClass} value={locationId} onChange={(e) => setLocationId(e.target.value)} required>
                <option value="">Select a location…</option>
                {locations.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.warehouse_code ?? ""} / {l.code} — {l.name}
                  </option>
                ))}
              </select>
            </FormField>
            <FormField id="quantity" label="Quantity">
              <Input type="number" min="0" step="any" value={quantity} onChange={(e) => setQuantity(e.target.value)} required />
            </FormField>
            <FormField id="date" label="Receipt date">
              <Input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
            </FormField>
            <div className="sm:col-span-2">
              <Button type="submit" loading={busy} disabled={!orgId}>
                Receive stock
              </Button>
            </div>
          </form>
        )}
      </Card>

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Receipts</h2>
        {receipts === null ? (
          <LoadingState label="Loading receipts…" />
        ) : receipts.length === 0 ? (
          <EmptyState title="No receipts yet" description="Posted receipts will be listed here." />
        ) : (
          <ul className="divide-y divide-line">
            {receipts.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center gap-3 py-3">
                <span className="font-medium text-ink">{r.reference}</span>
                <span className="text-sm text-inksoft">Qty {r.quantity}</span>
                <Badge tone={r.status === "posted" ? "success" : "neutral"}>{r.status}</Badge>
                {r.status === "posted" ? (
                  <Button variant="ghost" size="sm" onClick={() => void onReverse(r)}>Reverse</Button>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
