"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { warehousingService } from "@/services/warehousing";
import { catalogueService } from "@/services/catalogue";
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
import type { MeasurementUnit, StorageLocation, Warehouse } from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

function errText(err: unknown, fallback: string) {
  return err instanceof ApiError ? err.detail : fallback;
}

export default function WarehousesPage() {
  const { orgs, orgId, setOrgId } = useActiveOrganisation();
  const [warehouses, setWarehouses] = useState<Warehouse[] | null>(null);
  const [units, setUnits] = useState<MeasurementUnit[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [selectedId, setSelectedId] = useState("");
  const [locations, setLocations] = useState<StorageLocation[] | null>(null);
  const [whCode, setWhCode] = useState("");
  const [whName, setWhName] = useState("");
  const [whAddress, setWhAddress] = useState("");
  const [capacityQty, setCapacityQty] = useState("");
  const [capacityUnitId, setCapacityUnitId] = useState("");
  const [locCode, setLocCode] = useState("");
  const [locName, setLocName] = useState("");
  const [locZone, setLocZone] = useState("");

  const loadWarehouses = useCallback(async (id: string) => {
    if (!id) return;
    try {
      const list = await warehousingService.warehouses(id);
      setWarehouses(list);
      setSelectedId((prev) => prev || list[0]?.id || "");
      setError(null);
    } catch (err) {
      setWarehouses(null);
      setError(errText(err, "Could not load warehouses."));
    }
  }, []);

  const loadLocations = useCallback(async (org: string, warehouseId: string) => {
    if (!org || !warehouseId) {
      setLocations([]);
      return;
    }
    try {
      setLocations(await warehousingService.locations(org, warehouseId));
    } catch (err) {
      setLocations(null);
      setError(errText(err, "Could not load storage locations."));
    }
  }, []);

  useEffect(() => {
    if (orgId) void loadWarehouses(orgId);
  }, [orgId, loadWarehouses]);

  useEffect(() => {
    if (orgId && selectedId) void loadLocations(orgId, selectedId);
  }, [orgId, selectedId, loadLocations]);

  useEffect(() => {
    catalogueService
      .units()
      .then(setUnits)
      .catch(() => setUnits([]));
  }, []);

  async function onOrgChange(nextId: string) {
    setOrgId(nextId);
    setWarehouses(null);
    setSelectedId("");
    try {
      await organisationService.switchTo(nextId);
    } catch {
      /* list call surfaces membership errors */
    }
    await loadWarehouses(nextId);
  }

  async function onCreateWarehouse(event: FormEvent) {
    event.preventDefault();
    if (!whName.trim()) {
      setError("Warehouse name is required.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const created = await warehousingService.createWarehouse(orgId, {
        code: whCode.trim() || undefined,
        name: whName.trim(),
        address: whAddress.trim(),
        capacity_quantity: capacityQty || null,
        capacity_unit_id: capacityUnitId || null,
      });
      setWhCode("");
      setWhName("");
      setWhAddress("");
      setCapacityQty("");
      setCapacityUnitId("");
      setNotice(`Warehouse ${created.code} created.`);
      await loadWarehouses(orgId);
    } catch (err) {
      setError(errText(err, "Could not create warehouse."));
    } finally {
      setBusy(false);
    }
  }

  async function onCreateLocation(event: FormEvent) {
    event.preventDefault();
    if (!selectedId) {
      setError("Select a warehouse first.");
      return;
    }
    if (!locName.trim()) {
      setError("Storage location name is required.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await warehousingService.createLocation(orgId, selectedId, {
        code: locCode.trim() || undefined,
        name: locName.trim(),
        zone: locZone.trim(),
      });
      setLocCode("");
      setLocName("");
      setLocZone("");
      setNotice("Storage location created.");
      await loadLocations(orgId, selectedId);
    } catch (err) {
      setError(errText(err, "Could not create storage location."));
    } finally {
      setBusy(false);
    }
  }

  async function archiveWarehouse(w: Warehouse) {
    if (!window.confirm(`Archive warehouse ${w.code}? It will no longer accept new locations.`)) return;
    setError(null);
    try {
      await warehousingService.updateWarehouse(orgId, w.id, { status: "archived" });
      setNotice(`Warehouse ${w.code} archived.`);
      await loadWarehouses(orgId);
    } catch (err) {
      setError(errText(err, "Could not archive warehouse."));
    }
  }

  async function archiveLocation(loc: StorageLocation) {
    if (!window.confirm(`Archive storage location ${loc.code}?`)) return;
    setError(null);
    try {
      await warehousingService.updateLocation(orgId, loc.id, { status: "archived" });
      setNotice(`Storage location ${loc.code} archived.`);
      await loadLocations(orgId, selectedId);
    } catch (err) {
      setError(errText(err, "Could not archive storage location."));
    }
  }

  const selected = warehouses?.find((w) => w.id === selectedId);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Inventory & warehousing"
        title="Warehouses"
        description="Organisation warehouses and their storage locations. Archived records remain available for history."
      />
      {orgs && orgs.length > 1 ? (
        <FormField id="org" label="Organisation">
          <select className={selectClass} value={orgId} onChange={(e) => void onOrgChange(e.target.value)}>
            {orgs.map((o) => (
              <option key={o.id} value={o.id}>
                {o.name}
              </option>
            ))}
          </select>
        </FormField>
      ) : null}
      {error ? <Alert variant="error" title="Something went wrong">{error}</Alert> : null}
      {notice ? <Alert variant="success">{notice}</Alert> : null}

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Warehouses</h2>
        {warehouses === null ? (
          <LoadingState label="Loading warehouses…" />
        ) : warehouses.length === 0 ? (
          <EmptyState title="No warehouses yet" description="Create your first warehouse below." />
        ) : (
          <ul className="divide-y divide-line">
            {warehouses.map((w) => (
              <li key={w.id} className="flex flex-wrap items-center gap-3 py-3">
                <button
                  type="button"
                  className={`text-left font-medium ${w.id === selectedId ? "text-field-dark underline" : "text-ink"}`}
                  onClick={() => setSelectedId(w.id)}
                >
                  {w.code} — {w.name}
                </button>
                <Badge tone={w.status === "active" ? "success" : "neutral"}>{w.status}</Badge>
                {w.capacity_quantity ? (
                  <span className="text-sm text-inksoft">
                    Capacity {w.capacity_quantity} {w.capacity_unit_code ?? ""}
                  </span>
                ) : null}
                {w.status === "active" ? (
                  <Button variant="ghost" size="sm" onClick={() => void archiveWarehouse(w)}>
                    Archive
                  </Button>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card className="p-4 sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">New warehouse</h2>
        <form className="grid gap-4 sm:grid-cols-2" onSubmit={(e) => void onCreateWarehouse(e)}>
          <FormField id="wh-code" label="Code" hint="Leave blank to generate one.">
            <Input value={whCode} onChange={(e) => setWhCode(e.target.value)} placeholder="WH-01" />
          </FormField>
          <FormField id="wh-name" label="Name" error={undefined}>
            <Input value={whName} onChange={(e) => setWhName(e.target.value)} required placeholder="Central warehouse" />
          </FormField>
          <FormField id="wh-address" label="Address">
            <Input value={whAddress} onChange={(e) => setWhAddress(e.target.value)} />
          </FormField>
          <div className="grid grid-cols-2 gap-3">
            <FormField id="wh-capacity" label="Capacity">
              <Input type="number" min="0" step="any" value={capacityQty} onChange={(e) => setCapacityQty(e.target.value)} />
            </FormField>
            <FormField id="wh-capacity-unit" label="Unit">
              <select className={selectClass} value={capacityUnitId} onChange={(e) => setCapacityUnitId(e.target.value)}>
                <option value="">—</option>
                {units.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.code}
                  </option>
                ))}
              </select>
            </FormField>
          </div>
          <div className="sm:col-span-2">
            <Button type="submit" loading={busy} disabled={!orgId}>
              Create warehouse
            </Button>
          </div>
        </form>
      </Card>

      <Card className="p-4 sm:p-6">
        <h2 className="mb-1 text-lg font-semibold text-ink">Storage locations</h2>
        <p className="mb-4 text-sm text-inksoft">
          {selected ? `${selected.code} — ${selected.name}` : "Select a warehouse above."}
        </p>
        {locations === null ? (
          <LoadingState label="Loading storage locations…" />
        ) : locations.length === 0 ? (
          <EmptyState title="No storage locations" description="Add a location for the selected warehouse." />
        ) : (
          <ul className="divide-y divide-line">
            {locations.map((loc) => (
              <li key={loc.id} className="flex flex-wrap items-center gap-3 py-3">
                <span className="font-medium text-ink">
                  {loc.code} — {loc.name}
                </span>
                {loc.zone ? <span className="text-sm text-inksoft">Zone {loc.zone}</span> : null}
                <Badge tone={loc.status === "active" ? "success" : "neutral"}>{loc.status}</Badge>
                {loc.status === "active" ? (
                  <Button variant="ghost" size="sm" onClick={() => void archiveLocation(loc)}>
                    Archive
                  </Button>
                ) : null}
              </li>
            ))}
          </ul>
        )}
        <form className="mt-6 grid gap-4 sm:grid-cols-3" onSubmit={(e) => void onCreateLocation(e)}>
          <FormField id="loc-code" label="Code" hint="Leave blank to generate one.">
            <Input value={locCode} onChange={(e) => setLocCode(e.target.value)} placeholder="A1" />
          </FormField>
          <FormField id="loc-name" label="Name">
            <Input value={locName} onChange={(e) => setLocName(e.target.value)} required placeholder="Bay A1" />
          </FormField>
          <FormField id="loc-zone" label="Zone">
            <Input value={locZone} onChange={(e) => setLocZone(e.target.value)} />
          </FormField>
          <div>
            <Button type="submit" loading={busy} disabled={!orgId || !selectedId}>
              Add storage location
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
