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
import type {
  StockAdjustment,
  StockHeader,
  StockIssue,
  StockLot,
  StockTransfer,
  StorageLocation,
} from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

const REASON_CODES = ["damage", "spoilage", "theft_shortage", "downgrade", "count_correction", "other"];

function errText(err: unknown, fallback: string) {
  return err instanceof ApiError ? err.detail : fallback;
}

function fieldText(header: StockHeader, key: string) {
  const v = header[key];
  return v === undefined || v === null ? "" : String(v);
}

export default function OperationsPage() {
  const { orgs, orgId, setOrgId } = useActiveOrganisation();
  const [lots, setLots] = useState<StockLot[] | null>(null);
  const [locations, setLocations] = useState<StorageLocation[]>([]);
  const [transfers, setTransfers] = useState<StockTransfer[] | null>(null);
  const [issues, setIssues] = useState<StockIssue[] | null>(null);
  const [adjustments, setAdjustments] = useState<StockAdjustment[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [trLot, setTrLot] = useState("");
  const [trFrom, setTrFrom] = useState("");
  const [trTo, setTrTo] = useState("");
  const [trQty, setTrQty] = useState("");
  const [trDate, setTrDate] = useState("");

  const [isLot, setIsLot] = useState("");
  const [isLoc, setIsLoc] = useState("");
  const [isQty, setIsQty] = useState("");
  const [isDate, setIsDate] = useState("");
  const [isDest, setIsDest] = useState("");

  const [adLot, setAdLot] = useState("");
  const [adLoc, setAdLoc] = useState("");
  const [adQty, setAdQty] = useState("");
  const [adDirection, setAdDirection] = useState("out");
  const [adReason, setAdReason] = useState("damage");
  const [adReasonText, setAdReasonText] = useState("");
  const [adDate, setAdDate] = useState("");

  const loadAll = useCallback(async (id: string) => {
    if (!id) return;
    try {
      const [lotList, whs, tr, iss, adj] = await Promise.all([
        warehousingService.lots(id),
        warehousingService.warehouses(id),
        warehousingService.transfers(id),
        warehousingService.issues(id),
        warehousingService.adjustments(id),
      ]);
      setLots(lotList);
      setTransfers(tr);
      setIssues(iss);
      setAdjustments(adj);
      const locLists = await Promise.all(whs.map((w) => warehousingService.locations(id, w.id)));
      const flat = locLists.flat().filter((l) => l.status === "active");
      setLocations(flat);
      setError(null);
    } catch (err) {
      setLots(null);
      setError(errText(err, "Could not load inventory operations."));
    }
  }, []);

  useEffect(() => {
    if (orgId) void loadAll(orgId);
  }, [orgId, loadAll]);

  async function onOrgChange(nextId: string) {
    setOrgId(nextId);
    setLots(null);
    try {
      await organisationService.switchTo(nextId);
    } catch {
      /* list call surfaces membership errors */
    }
    await loadAll(nextId);
  }

  function qtyValue(raw: string) {
    const qty = Number(raw);
    return Number.isNaN(qty) || qty <= 0 ? null : qty;
  }

  async function run(action: () => Promise<unknown>, success: string, clear: () => void) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await action();
      clear();
      setNotice(success);
      await loadAll(orgId);
    } catch (err) {
      setError(errText(err, "Operation was rejected."));
    } finally {
      setBusy(false);
    }
  }

  async function onTransfer(event: FormEvent) {
    event.preventDefault();
    const qty = qtyValue(trQty);
    if (!trLot || !trFrom || !trTo) return setError("Select a lot and both locations.");
    if (qty === null) return setError("Quantity must be greater than zero.");
    if (!trDate) return setError("Operation date is required.");
    await run(
      () => warehousingService.createTransfer(orgId, { lot_id: trLot, from_location_id: trFrom, to_location_id: trTo, quantity: qty, operation_date: trDate }),
      "Transfer posted.",
      () => { setTrQty(""); setTrDate(""); },
    );
  }

  async function onIssue(event: FormEvent) {
    event.preventDefault();
    const qty = qtyValue(isQty);
    if (!isLot || !isLoc) return setError("Select a lot and a location.");
    if (qty === null) return setError("Quantity must be greater than zero.");
    if (!isDate) return setError("Operation date is required.");
    await run(
      () => warehousingService.createIssue(orgId, { lot_id: isLot, location_id: isLoc, quantity: qty, operation_date: isDate, destination: isDest.trim() }),
      "Issue posted.",
      () => { setIsQty(""); setIsDate(""); setIsDest(""); },
    );
  }

  async function onAdjustment(event: FormEvent) {
    event.preventDefault();
    const qty = qtyValue(adQty);
    if (!adLot || !adLoc) return setError("Select a lot and a location.");
    if (qty === null) return setError("Quantity must be greater than zero.");
    if (!adDate) return setError("Operation date is required.");
    if (adReason === "other" && !adReasonText.trim()) return setError("Reason text is required for 'other' adjustments.");
    await run(
      () => warehousingService.createAdjustment(orgId, {
        lot_id: adLot,
        location_id: adLoc,
        quantity: qty,
        direction: adDirection,
        reason_code: adReason,
        reason_text: adReasonText.trim(),
        operation_date: adDate,
      }),
      "Adjustment posted.",
      () => { setAdQty(""); setAdDate(""); setAdReasonText(""); },
    );
  }

  async function reverse(kind: string, header: StockHeader) {
    const reason = window.prompt(`Reversal reason for ${header.reference} (required):`);
    if (!reason || !reason.trim()) return;
    if (!window.confirm(`Reverse ${kind} ${header.reference}? This posts compensating movements and cannot be edited.`)) return;
    setError(null);
    try {
      if (kind === "transfer") await warehousingService.reverseTransfer(orgId, header.id, reason.trim());
      else if (kind === "issue") await warehousingService.reverseIssue(orgId, header.id, reason.trim());
      else await warehousingService.reverseAdjustment(orgId, header.id, reason.trim());
      setNotice(`${header.reference} reversed.`);
      await loadAll(orgId);
    } catch (err) {
      setError(errText(err, "Reversal was rejected."));
    }
  }

  const lotOptions = (lots ?? []).map((l) => (
    <option key={l.id} value={l.id}>
      {l.commodity_code} ({l.unit_code}){l.grade_name ? ` · ${l.grade_name}` : ""} — balance {l.total_balance}
    </option>
  ));
  const locOptions = locations.map((l) => (
    <option key={l.id} value={l.id}>
      {l.warehouse_code ?? ""} / {l.code} — {l.name}
    </option>
  ));

  function HeaderList({ title, items, kind, describe }: { title: string; items: StockHeader[] | null; kind: string; describe: (h: StockHeader) => string }) {
    return (
      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">{title}</h2>
        {items === null ? (
          <LoadingState label={`Loading ${title.toLowerCase()}…`} />
        ) : items.length === 0 ? (
          <EmptyState title={`No ${title.toLowerCase()} yet`} description="Posted records will be listed here." />
        ) : (
          <ul className="divide-y divide-line">
            {items.map((h) => (
              <li key={h.id} className="flex flex-wrap items-center gap-3 py-3">
                <span className="font-medium text-ink">{h.reference}</span>
                <span className="text-sm text-inksoft">{describe(h)}</span>
                <Badge tone={h.status === "posted" ? "success" : "neutral"}>{h.status}</Badge>
                {h.status === "posted" ? (
                  <Button variant="ghost" size="sm" onClick={() => void reverse(kind, h)}>Reverse</Button>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Inventory & warehousing"
        title="Stock operations"
        description="Transfers, issues and adjustments post immutable ledger movements. Locations under an open stock count are frozen."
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
      {lots === null ? <LoadingState label="Loading operations data…" /> : null}

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Transfer stock</h2>
        <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => void onTransfer(e)}>
          <FormField id="tr-lot" label="Stock lot">
            <select className={selectClass} value={trLot} onChange={(e) => setTrLot(e.target.value)} required>
              <option value="">Select a lot…</option>{lotOptions}
            </select>
          </FormField>
          <FormField id="tr-qty" label="Quantity">
            <Input type="number" min="0" step="any" value={trQty} onChange={(e) => setTrQty(e.target.value)} required />
          </FormField>
          <FormField id="tr-from" label="From location">
            <select className={selectClass} value={trFrom} onChange={(e) => setTrFrom(e.target.value)} required>
              <option value="">Select…</option>{locOptions}
            </select>
          </FormField>
          <FormField id="tr-to" label="To location">
            <select className={selectClass} value={trTo} onChange={(e) => setTrTo(e.target.value)} required>
              <option value="">Select…</option>{locOptions}
            </select>
          </FormField>
          <FormField id="tr-date" label="Operation date">
            <Input type="date" value={trDate} onChange={(e) => setTrDate(e.target.value)} required />
          </FormField>
          <div className="flex items-end">
            <Button type="submit" loading={busy} disabled={!orgId}>Post transfer</Button>
          </div>
        </form>
      </Card>

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Issue stock</h2>
        <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => void onIssue(e)}>
          <FormField id="is-lot" label="Stock lot">
            <select className={selectClass} value={isLot} onChange={(e) => setIsLot(e.target.value)} required>
              <option value="">Select a lot…</option>{lotOptions}
            </select>
          </FormField>
          <FormField id="is-loc" label="Location">
            <select className={selectClass} value={isLoc} onChange={(e) => setIsLoc(e.target.value)} required>
              <option value="">Select…</option>{locOptions}
            </select>
          </FormField>
          <FormField id="is-qty" label="Quantity">
            <Input type="number" min="0" step="any" value={isQty} onChange={(e) => setIsQty(e.target.value)} required />
          </FormField>
          <FormField id="is-date" label="Operation date">
            <Input type="date" value={isDate} onChange={(e) => setIsDate(e.target.value)} required />
          </FormField>
          <FormField id="is-dest" label="Destination (optional)">
            <Input value={isDest} onChange={(e) => setIsDest(e.target.value)} placeholder="Dispatcher / vehicle / buyer reference" />
          </FormField>
          <div className="flex items-end">
            <Button type="submit" loading={busy} disabled={!orgId}>Post issue</Button>
          </div>
        </form>
      </Card>

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Adjust stock</h2>
        <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => void onAdjustment(e)}>
          <FormField id="ad-lot" label="Stock lot">
            <select className={selectClass} value={adLot} onChange={(e) => setAdLot(e.target.value)} required>
              <option value="">Select a lot…</option>{lotOptions}
            </select>
          </FormField>
          <FormField id="ad-loc" label="Location">
            <select className={selectClass} value={adLoc} onChange={(e) => setAdLoc(e.target.value)} required>
              <option value="">Select…</option>{locOptions}
            </select>
          </FormField>
          <FormField id="ad-dir" label="Direction">
            <select className={selectClass} value={adDirection} onChange={(e) => setAdDirection(e.target.value)}>
              <option value="in">Stock in</option>
              <option value="out">Stock out</option>
            </select>
          </FormField>
          <FormField id="ad-qty" label="Quantity">
            <Input type="number" min="0" step="any" value={adQty} onChange={(e) => setAdQty(e.target.value)} required />
          </FormField>
          <FormField id="ad-reason" label="Reason">
            <select className={selectClass} value={adReason} onChange={(e) => setAdReason(e.target.value)}>
              {REASON_CODES.map((r) => (
                <option key={r} value={r}>{r.replaceAll("_", " ")}</option>
              ))}
            </select>
          </FormField>
          <FormField id="ad-date" label="Operation date">
            <Input type="date" value={adDate} onChange={(e) => setAdDate(e.target.value)} required />
          </FormField>
          {adReason === "other" ? (
            <FormField id="ad-reason-text" label="Reason detail" error={undefined}>
              <Input value={adReasonText} onChange={(e) => setAdReasonText(e.target.value)} required />
            </FormField>
          ) : null}
          <div className="flex items-end">
            <Button type="submit" loading={busy} disabled={!orgId}>Post adjustment</Button>
          </div>
        </form>
      </Card>

      <HeaderList title="Transfers" items={transfers} kind="transfer" describe={(h) => `${fieldText(h, "from_location_code")} → ${fieldText(h, "to_location_code")} · qty ${h.quantity}`} />
      <HeaderList title="Issues" items={issues} kind="issue" describe={(h) => `${fieldText(h, "location_code")} · qty ${h.quantity}`} />
      <HeaderList title="Adjustments" items={adjustments} kind="adjustment" describe={(h) => `${fieldText(h, "direction")} · ${fieldText(h, "reason_code")} · qty ${h.quantity}`} />
    </div>
  );
}
