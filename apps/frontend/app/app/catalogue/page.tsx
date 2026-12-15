"use client";

import { useCallback, useEffect, useState } from "react";
import { catalogueService } from "@/services/catalogue";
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
import type { Commodity, CommodityCategory, CommodityGrade, MeasurementUnit, QualityAttribute } from "@/lib/types";

const selectClass =
  "h-11 w-full rounded-lg border border-line bg-surface px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-field/40 disabled:text-muted";

export default function CataloguePage() {
  const [categories, setCategories] = useState<CommodityCategory[] | null>(null);
  const [commodities, setCommodities] = useState<Commodity[] | null>(null);
  const [units, setUnits] = useState<MeasurementUnit[]>([]);
  const [grades, setGrades] = useState<CommodityGrade[]>([]);
  const [attributes, setAttributes] = useState<QualityAttribute[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [busy, setBusy] = useState(false);

  const loadCommodities = useCallback(async (q: string, cat: string) => {
    setBusy(true);
    try {
      setCommodities(await catalogueService.commodities({ search: q.trim() || undefined, category_id: cat || undefined }));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Could not load the catalogue.");
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        // Catalogue access is checked against the active organisation
        // (catalogue.view); ensure one is selected in the session.
        const mine = await organisationService.mine();
        const current = mine.find((o) => o.is_active) ?? mine[0];
        if (current && !current.is_active) await organisationService.switchTo(current.id);
        const [cats, comms, us, gs, attrs] = await Promise.all([
          catalogueService.categories(),
          catalogueService.commodities(),
          catalogueService.units(),
          catalogueService.grades(),
          catalogueService.qualityAttributes(),
        ]);
        if (!active) return;
        setCategories(cats);
        setCommodities(comms);
        setUnits(us);
        setGrades(gs);
        setAttributes(attrs);
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.detail : "Could not load the catalogue.");
      }
    })();
    return () => { active = false; };
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Phase 2"
        title="Commodity catalogue"
        description="Shared global reference data maintained by UTS. Organisations reference these commodities; they never define their own copies."
      />
      {error ? <Alert variant="error">{error}</Alert> : null}
      {!categories ? (
        <LoadingState label="Loading catalogue..." />
      ) : (
        <>
          <Card className="p-5">
            <form
              className="grid gap-4 sm:grid-cols-[1fr_220px_auto]"
              onSubmit={(e) => { e.preventDefault(); void loadCommodities(search, categoryId); }}
            >
              <FormField id="catalogue-search" label="Search commodities">
                <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="e.g. maize" />
              </FormField>
              <FormField id="catalogue-category" label="Category">
                <select id="catalogue-category" className={selectClass} value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                  <option value="">All categories</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </FormField>
              <div className="flex items-end">
                <Button type="submit" loading={busy}>Search</Button>
              </div>
            </form>
          </Card>

          {commodities === null ? (
            <LoadingState label="Loading commodities..." />
          ) : commodities.length === 0 ? (
            <EmptyState title="No commodities match" description="Try a different search term or category." />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {commodities.map((c) => (
                <Card key={c.id} className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <h2 className="font-semibold text-ink">{c.name}</h2>
                    <Badge tone="forest">{c.code}</Badge>
                  </div>
                  <p className="mt-1 text-sm text-inksoft">{c.category_name}</p>
                </Card>
              ))}
            </div>
          )}

          <div className="grid gap-4 md:grid-cols-3">
            <Card className="p-5">
              <h2 className="font-semibold text-ink">Measurement units</h2>
              <ul className="mt-3 space-y-1.5 text-sm text-inksoft">
                {units.map((u) => (
                  <li key={u.id}><span className="font-medium text-ink">{u.symbol}</span> — {u.name} <span className="text-muted">({u.dimension})</span></li>
                ))}
              </ul>
            </Card>
            <Card className="p-5">
              <h2 className="font-semibold text-ink">Grades</h2>
              <ul className="mt-3 space-y-1.5 text-sm text-inksoft">
                {grades.map((g) => (
                  <li key={g.id}><span className="font-medium text-ink">{g.code}</span> — {g.name}</li>
                ))}
              </ul>
            </Card>
            <Card className="p-5">
              <h2 className="font-semibold text-ink">Quality attributes</h2>
              <ul className="mt-3 space-y-1.5 text-sm text-inksoft">
                {attributes.map((a) => (
                  <li key={a.id}>{a.name}{a.unit ? <span className="text-muted"> ({a.unit})</span> : null}</li>
                ))}
              </ul>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
