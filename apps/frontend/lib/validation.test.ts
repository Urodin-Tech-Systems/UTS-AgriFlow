import { describe, expect, it } from "vitest";
import { compactErrors, confirmPasswordError, emailError, passwordError, requiredError } from "./validation";

describe("validation helpers", () => {
  it("requires non-blank values", () => {
    expect(requiredError("  ", "Email")).toBe("Email is required.");
    expect(requiredError("x")).toBeUndefined();
  });
  it("validates email shape", () => {
    expect(emailError("")).toBeDefined();
    expect(emailError("not-an-email")).toBeDefined();
    expect(emailError("user@example.test")).toBeUndefined();
  });
  it("enforces minimum password rules locally", () => {
    expect(passwordError("short")).toBeDefined();
    expect(passwordError("12345678")).toBeDefined();
    expect(passwordError("long-enough-passphrase")).toBeUndefined();
  });
  it("checks confirmation matches", () => {
    expect(confirmPasswordError("abc12345", "abc12346")).toBeDefined();
    expect(confirmPasswordError("abc12345", "abc12345")).toBeUndefined();
  });
  it("compacts undefined errors away", () => {
    expect(compactErrors({ a: undefined, b: "boom" })).toEqual({ b: "boom" });
  });
});
