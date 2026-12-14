import { describe, expect, it } from "vitest";
import { formatQuantity } from "./format";

describe("formatQuantity", () => {
  it("formats a quantity with its unit", () => {
    expect(formatQuantity(1000, "kg")).toContain("kg");
  });
});
