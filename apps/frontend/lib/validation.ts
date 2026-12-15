/** Client-side form validation. The backend remains authoritative. */

export function requiredError(value: string | undefined, label = "This field"): string | undefined {
  if (!value || !value.trim()) return `${label} is required.`;
  return undefined;
}

export function emailError(value: string | undefined): string | undefined {
  const required = requiredError(value, "Email address");
  if (required) return required;
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value!.trim())) {
    return "Enter a valid email address.";
  }
  return undefined;
}

export function passwordError(value: string | undefined): string | undefined {
  const required = requiredError(value, "Password");
  if (required) return required;
  if (value!.length < 8) return "Password must be at least 8 characters.";
  if (/^\d+$/.test(value!)) return "Password cannot be entirely numeric.";
  return undefined;
}

export function confirmPasswordError(password: string, confirmation: string | undefined): string | undefined {
  const required = requiredError(confirmation, "Password confirmation");
  if (required) return required;
  if (confirmation !== password) return "Passwords do not match.";
  return undefined;
}

export function optionalTokenError(value: string | undefined): string | undefined {
  return requiredError(value, "Token");
}

/** Compact a list of per-field messages, dropping fields without errors. */
export function compactErrors(errors: Record<string, string | undefined>): Record<string, string> {
  const out: Record<string, string> = {};
  for (const [key, message] of Object.entries(errors)) {
    if (message) out[key] = message;
  }
  return out;
}
