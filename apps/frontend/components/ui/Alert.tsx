import type { ReactNode } from "react";

export type AlertVariant = "info" | "success" | "warning" | "error";

const variantClasses: Record<AlertVariant, string> = {
  info: "border-info/40 bg-info-bg text-ink",
  success: "border-success/40 bg-success-bg text-ink",
  warning: "border-warning/40 bg-warning-bg text-ink",
  error: "border-danger/40 bg-danger-bg text-ink",
};

const markerClasses: Record<AlertVariant, string> = {
  info: "bg-info text-white",
  success: "bg-success text-white",
  warning: "bg-warning text-white",
  error: "bg-danger text-white",
};

const markers: Record<AlertVariant, string> = {
  info: "i",
  success: "✓",
  warning: "!",
  error: "×",
};

export function Alert({ variant = "info", title, children }: { variant?: AlertVariant; title?: string; children: ReactNode }) {
  return (
    <div
      role={variant === "error" ? "alert" : "status"}
      className={`flex gap-3 rounded-lg border px-4 py-3 text-sm ${variantClasses[variant]}`}
    >
      <span
        aria-hidden="true"
        className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-xs font-bold ${markerClasses[variant]}`}
      >
        {markers[variant]}
      </span>
      <div>
        {title ? <p className="font-semibold">{title}</p> : null}
        <div className="text-inksoft [&_a]:font-medium [&_a]:text-field-dark [&_a]:underline">{children}</div>
      </div>
    </div>
  );
}
