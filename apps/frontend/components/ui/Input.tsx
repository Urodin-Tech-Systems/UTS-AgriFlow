import { forwardRef, type InputHTMLAttributes } from "react";

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  invalid?: boolean;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { invalid = false, className = "", ...rest },
  ref,
) {
  return (
    <input
      ref={ref}
      aria-invalid={invalid || undefined}
      className={`h-11 w-full rounded-lg border bg-surface px-3 text-base text-ink placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-field/40 disabled:bg-background disabled:text-muted ${
        invalid ? "border-danger" : "border-line hover:border-muted"
      } ${className}`}
      {...rest}
    />
  );
});
