"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { warehousingService } from "@/services/warehousing";
import { catalogueService } from "@/services/catalogue";
import { organisationService } from "@/services/organisations";
import { useActiveOrganisation } from "@/lib/useOrganisation";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { EmptyState } from "@/components/ui/EmptyState";
import { LoadingState } from "@/components/ui/LoadingState";
import { ApiError } from "@/lib/api";
import type { Commodity, InventoryMovement, StockBalance, StockLot } from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

function errText(err: unknown, fallback: string) {
  return err instanceof ApiError ? err.detail : fallback;
}

function provText(lot: StockLot | null, key: string) {
  const v = lot?.provenance?.[key];
  return v === undefined || v === null ? "—" : String(v);
}

export default function InventoryPage() {
  const { orgs, orgId, setOrgId } = useActiveOrganisation();
  const [balances, setBalances] = useState<StockBalance[] | null>(null);
  const [lots, setLots] = useState<StockLot[] | null>(null);
  const [commodities, setCommodities] = useState<Commodity[]>([]);
  const [commodityId, setCommodityId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [selectedLot, setSelectedLot] = useState<StockLot | null>(null);
  const [movements, setMovements] = useState<InventoryMovement[] | null>(null);

  const load = useCallback(async (id: string, commodity: string) => {
    if (!id) return;
    try {
      const [b, l] = await Promise.all([
        warehousingService.balances(id, { commodity_id: commodity || undefined }),
        warehousingService.lots(id),
      ]);
      setBalances(b);
      setLots(l);
      setError(null);
    } catch (err) {
      setBalances(null);
      setLots(null);
      setError(errText(err, "Could not load inventory."));
    }
  }, []);

  useEffect(() => {
    if (orgId) void load(orgId, commodityId);
  }, [orgId, commodityId, load]);

  useEffect(() => {
    catalogueService
      .commodities()
      .then(setCommodities)
      .catch(() => setCommodities([]));
  }, []);

  async function onOrgChange(nextId: string) {
    setOrgId(nextId);
    setBalances(null);
    setSelectedLot(null);
    setMovements(null);
    try {
      await organisationService.switchTo(nextId);
    } catch {
      /* list call surfaces membership errors */
    }
    await load(nextId, commodityId);
  }

  async function viewLot(lot: StockLot) {
    setError(null);
    try {
      const detail = await warehousingService.getLot(orgId, lot.id);
      setSelectedLot(detail);
      setMovements(detail.movements ?? []);
    } catch (err) {
      setError(errText(err, "Could not load lot provenance."));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Inventory & warehousing"
        title="Inventory"
        description="Stock balances are derived from the immutable movement ledger. Select a lot to see its provenance and movement history."
        actions={
          <>
            <Link href="/app/inventory/receipts"><Button variant="secondary" size="sm">Receipts</Button></Link>
            <Link href="/app/inventory/operations"><Button variant="secondary" size="sm">Operations</Button></Link>
            <Link href="/app/inventory/counts"><Button variant="secondary" size="sm">Stock counts</Button></Link>
          </>
        }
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

      <div className="max-w-xs">
        <FormField id="commodity-filter" label="Filter by commodity" hint="Balances only; lots below are unfiltered.">
          <select className={selectClass} value={commodityId} onChange={(e) => setCommodityId(e.target.value)}>
            <option value="">All commodities</option>
            {commodities.map((c) => (
              <option key={c.id} value={c.id}>{c.name} ({c.code})</option>
            ))}
          </select>
        </FormField>
      </div>

      <Card className="overflow-x-auto p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Stock balances</h2>
        {balances === null ? (
          <LoadingState label="Loading balances…" />
        ) : balances.length === 0 ? (
          <EmptyState title="No stock on hand" description="Received stock will appear here once receipts are posted." />
        ) : (
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead>
              <tr className="border-b border-line text-inksoft">
                <th className="py-2 pr-3 font-medium">Commodity</th>
                <th className="py-2 pr-3 font-medium">Grade</th>
                <th className="py-2 pr-3 font-medium">Warehouse / location</th>
                <th className="py-2 pr-3 font-medium">Batch</th>
                <th className="py-2 font-medium">On hand</th>
              </tr>
            </thead>
            <tbody>
              {balances.map((b) => (
                <tr key={`${b.lot_id}-${b.location_id}`} className="border-b border-line/60">
                  <td className="py-2 pr-3">{b.commodity_name ?? b.commodity_code} ({b.unit_code})</td>
                  <td className="py-2 pr-3">{b.grade_name ?? "—"}</td>
                  <td className="py-2 pr-3">{b.warehouse_code ?? "—"} / {b.location_code}</td>
                  <td className="py-2 pr-3">{b.aggregation_batch_reference ?? "—"}</td>
                  <td className="py-2 font-semibold">{b.quantity_on_hand}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Stock lots</h2>
        {lots === null ? (
          <LoadingState label="Loading stock lots…" />
        ) : lots.length === 0 ? (
          <EmptyState title="No stock lots" description="A lot is created for each stock receipt." />
        ) : (
          <ul className="divide-y divide-line">
            {lots.map((lot) => (
              <li key={lot.id} className="flex flex-wrap items-center gap-3 py-3">
                <span className="font-medium text-ink">
                  {lot.commodity_name ?? lot.commodity_code} ({lot.unit_code})
                  {lot.grade_name ? ` · ${lot.grade_name}` : ""}
                </span>
                <span className="text-sm text-inksoft">Balance {lot.total_balance}</span>
                <span className="text-sm text-inksoft">Received {lot.received_date ?? "—"}</span>
                <Button variant="ghost" size="sm" onClick={() => void viewLot(lot)}>Provenance</Button>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {selectedLot ? (
        <Card className="p-4 sm:p-6">
          <h2 className="mb-2 text-lg font-semibold text-ink">Lot provenance</h2>
          <dl className="grid gap-2 text-sm sm:grid-cols-2">
            <div><dt className="font-medium text-inksoft">Source type</dt><dd>{provText(selectedLot, "source_type")}</dd></div>
            <div><dt className="font-medium text-inksoft">Source reference</dt><dd>{provText(selectedLot, "source_reference")}</dd></div>
            <div><dt className="font-medium text-inksoft">Receipt reference</dt><dd>{provText(selectedLot, "receipt_reference")}</dd></div>
            <div><dt className="font-medium text-inksoft">Aggregation batch</dt><dd>{selectedLot.aggregation_batch_reference ?? provText(selectedLot, "aggregation_batch_reference")}</dd></div>
            <div><dt className="font-medium text-inksoft">Producer</dt><dd>{provText(selectedLot, "producer_name")}</dd></div>
            <div><dt className="font-medium text-inksoft">Received date</dt><dd>{selectedLot.received_date ?? "—"}</dd></div>
          </dl>
          <h3 className="mb-3 mt-6 font-semibold text-ink">Movement history</h3>
          {movements === null || movements.length === 0 ? (
            <p className="text-sm text-inksoft">No movements recorded for this lot.</p>
          ) : (
            <table className="w-full min-w-[560px] text-left text-sm">
              <thead>
                <tr className="border-b border-line text-inksoft">
                  <th className="py-2 pr-3 font-medium">Type</th>
                  <th className="py-2 pr-3 font-medium">Location</th>
                  <th className="py-2 pr-3 font-medium">Quantity</th>
                  <th className="py-2 font-medium">When</th>
                </tr>
              </thead>
              <tbody>
                {movements.map((m) => (
                  <tr key={m.id} className="border-b border-line/60">
                    <td className="py-2 pr-3">{m.movement_type}</td>
                    <td className="py-2 pr-3">{m.location_code ?? "—"}</td>
                    <td className="py-2 pr-3 font-semibold">{m.quantity}</td>
                    <td className="py-2">{m.created_at ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      ) : null}
    </div>
  );
}
