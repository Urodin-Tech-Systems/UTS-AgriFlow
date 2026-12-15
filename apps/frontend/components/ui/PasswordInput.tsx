"use client";

import { forwardRef, useState } from "react";
import { Input, type InputProps } from "./Input";

export const PasswordInput = forwardRef<HTMLInputElement, InputProps>(function PasswordInput(
  { autoComplete = "current-password", ...rest },
  ref,
) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="relative">
      <Input ref={ref} type={visible ? "text" : "password"} autoComplete={autoComplete} className="pr-20" {...rest} />
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        aria-pressed={visible}
        aria-label={visible ? "Hide password" : "Show password"}
        className="absolute inset-y-0 right-0 flex items-center rounded-r-lg px-3 text-sm font-medium text-field-dark hover:bg-field-light focus-visible:outline focus-visible:outline-2 focus-visible:outline-field"
      >
        {visible ? "Hide" : "Show"}
      </button>
    </div>
  );
});
