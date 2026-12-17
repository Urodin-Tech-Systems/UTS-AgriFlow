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
import type { StockCount, StockLot, StorageLocation } from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

function errText(err: unknown, fallback: string) {
  return err instanceof ApiError ? err.detail : fallback;
}

export default function CountsPage() {
  const { orgs, orgId, setOrgId } = useActiveOrganisation();
  const [counts, setCounts] = useState<StockCount[] | null>(null);
  const [locations, setLocations] = useState<StorageLocation[]>([]);
  const [lots, setLots] = useState<StockLot[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [locationId, setLocationId] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [lineLotId, setLineLotId] = useState("");
  const [countedQty, setCountedQty] = useState("");

  const loadAll = useCallback(async (id: string) => {
    if (!id) return;
    try {
      const [countList, whs, lotList] = await Promise.all([
        warehousingService.counts(id),
        warehousingService.warehouses(id),
        warehousingService.lots(id),
      ]);
      setCounts(countList);
      setLots(lotList);
      const locLists = await Promise.all(whs.map((w) => warehousingService.locations(id, w.id)));
      setLocations(locLists.flat().filter((l) => l.status === "active"));
      setSelectedId((prev) => prev || countList.find((c) => c.status === "open")?.id || countList[0]?.id || "");
      setError(null);
    } catch (err) {
      setCounts(null);
      setError(errText(err, "Could not load stock counts."));
    }
  }, []);

  useEffect(() => {
    if (orgId) void loadAll(orgId);
  }, [orgId, loadAll]);

  async function onOrgChange(nextId: string) {
    setOrgId(nextId);
    setCounts(null);
    setSelectedId("");
    try {
      await organisationService.switchTo(nextId);
    } catch {
      /* list call surfaces membership errors */
    }
    await loadAll(nextId);
  }

  async function onOpen(event: FormEvent) {
    event.preventDefault();
    if (!locationId) {
      setError("Select a storage location to count.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const created = await warehousingService.createCount(orgId, { location_id: locationId });
      setSelectedId(created.id);
      setNotice(`Count ${created.reference} opened. The location is now frozen for stock operations.`);
      await loadAll(orgId);
    } catch (err) {
      setError(errText(err, "Could not open the stock count."));
    } finally {
      setBusy(false);
    }
  }

  async function onAddLine(event: FormEvent) {
    event.preventDefault();
    if (!selectedId || !lineLotId) {
      setError("Select a lot for the count line.");
      return;
    }
    const qty = Number(countedQty);
    if (Number.isNaN(qty) || qty < 0) {
      setError("Counted quantity must be zero or greater.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await warehousingService.addCountLine(orgId, selectedId, { lot_id: lineLotId, counted_quantity: qty });
      setCountedQty("");
      setNotice("Count line recorded.");
      await loadAll(orgId);
    } catch (err) {
      setError(errText(err, "Could not record the count line."));
    } finally {
      setBusy(false);
    }
  }

  async function onComplete(count: StockCount) {
    if (!window.confirm(`Complete count ${count.reference}? Variance movements will be posted and the location unfrozen.`)) return;
    setError(null);
    try {
      await warehousingService.completeCount(orgId, count.id);
      setNotice(`Count ${count.reference} completed.`);
      await loadAll(orgId);
    } catch (err) {
      setError(errText(err, "Count completion failed; the count remains open."));
    }
  }

  async function onCancel(count: StockCount) {
    const reason = window.prompt(`Cancellation reason for count ${count.reference} (required):`);
    if (!reason || !reason.trim()) return;
    if (!window.confirm(`Cancel count ${count.reference}? No movements will be posted and the location will be unfrozen.`)) return;
    setError(null);
    try {
      await warehousingService.cancelCount(orgId, count.id, reason.trim());
      setNotice(`Count ${count.reference} cancelled.`);
      await loadAll(orgId);
    } catch (err) {
      setError(errText(err, "Count cancellation was rejected."));
    }
  }

  const selected = counts?.find((c) => c.id === selectedId);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Inventory & warehousing"
        title="Stock counts"
        description="Opening a count freezes its location: receipts, transfers, issues, adjustments and reversals are blocked until the count is completed or cancelled."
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
        <h2 className="mb-4 text-lg font-semibold text-ink">Open a count</h2>
        <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => void onOpen(e)}>
          <FormField id="count-location" label="Storage location">
            <select className={selectClass} value={locationId} onChange={(e) => setLocationId(e.target.value)} required>
              <option value="">Select a location…</option>
              {locations.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.warehouse_code ?? ""} / {l.code} — {l.name}
                </option>
              ))}
            </select>
          </FormField>
          <div className="flex items-end">
            <Button type="submit" loading={busy} disabled={!orgId}>Open count</Button>
          </div>
        </form>
      </Card>

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Counts</h2>
        {counts === null ? (
          <LoadingState label="Loading stock counts…" />
        ) : counts.length === 0 ? (
          <EmptyState title="No stock counts yet" description="Open a count above to begin a physical inventory check." />
        ) : (
          <ul className="divide-y divide-line">
            {counts.map((c) => (
              <li key={c.id} className="flex flex-wrap items-center gap-3 py-3">
                <button
                  type="button"
                  className={`font-medium ${c.id === selectedId ? "text-field-dark underline" : "text-ink"}`}
                  onClick={() => setSelectedId(c.id)}
                >
                  {c.reference}
                </button>
                <span className="text-sm text-inksoft">{c.location_code ?? "—"}</span>
                <Badge tone={c.status === "open" ? "warning" : c.status === "completed" ? "success" : "neutral"}>{c.status}</Badge>
                {c.status === "open" ? (
                  <>
                    <Button variant="secondary" size="sm" onClick={() => void onComplete(c)}>Complete</Button>
                    <Button variant="ghost" size="sm" onClick={() => void onCancel(c)}>Cancel</Button>
                  </>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </Card>

      {selected ? (
        <Card className="p-4 sm:p-6">
          <h2 className="mb-4 text-lg font-semibold text-ink">
            Count {selected.reference} — {selected.location_code ?? ""}
          </h2>
          {selected.lines.length === 0 ? (
            <p className="text-sm text-inksoft">No count lines recorded yet. System quantities are snapshotted when the count opens.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[520px] text-left text-sm">
                <thead>
                  <tr className="border-b border-line text-inksoft">
                    <th className="py-2 pr-3 font-medium">Commodity</th>
                    <th className="py-2 pr-3 font-medium">System qty (frozen)</th>
                    <th className="py-2 pr-3 font-medium">Counted qty</th>
                    <th className="py-2 font-medium">Variance</th>
                  </tr>
                </thead>
                <tbody>
                  {selected.lines.map((line) => (
                    <tr key={line.id} className="border-b border-line/60">
                      <td className="py-2 pr-3">{line.commodity_code ?? "—"} ({line.unit_code ?? "—"})</td>
                      <td className="py-2 pr-3">{line.system_quantity}</td>
                      <td className="py-2 pr-3">{line.counted_quantity ?? "—"}</td>
                      <td className="py-2">{line.variance_quantity ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {selected.status === "open" ? (
            <form className="mt-6 grid gap-4 sm:grid-cols-3" onSubmit={(e) => void onAddLine(e)}>
              <FormField id="line-lot" label="Stock lot">
                <select className={selectClass} value={lineLotId} onChange={(e) => setLineLotId(e.target.value)} required>
                  <option value="">Select a lot…</option>
                  {lots.map((l) => (
                    <option key={l.id} value={l.id}>
                      {l.commodity_code} ({l.unit_code}){l.grade_name ? ` · ${l.grade_name}` : ""}
                    </option>
                  ))}
                </select>
              </FormField>
              <FormField id="line-qty" label="Counted quantity">
                <Input type="number" min="0" step="any" value={countedQty} onChange={(e) => setCountedQty(e.target.value)} required />
              </FormField>
              <div className="flex items-end">
                <Button type="submit" loading={busy}>Record count line</Button>
              </div>
            </form>
          ) : null}
        </Card>
      ) : null}
    </div>
  );
}
