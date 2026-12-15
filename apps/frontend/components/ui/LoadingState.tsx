export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div role="status" aria-live="polite" className="flex items-center justify-center gap-3 py-10 text-inksoft">
      <span aria-hidden="true" className="h-6 w-6 animate-spin rounded-full border-[3px] border-field-light border-t-field" />
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
}
