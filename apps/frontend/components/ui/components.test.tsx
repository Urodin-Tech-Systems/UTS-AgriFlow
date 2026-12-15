import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Alert } from "./Alert";
import { Badge } from "./Badge";
import { Button } from "./Button";
import { FormField } from "./FormField";
import { Input } from "./Input";

describe("UI components (server-rendered)", () => {
  it("Button renders label and disables while loading with aria-busy", () => {
    const html = renderToStaticMarkup(<Button loading>Save</Button>);
    expect(html).toContain("Save");
    expect(html).toContain("disabled");
    expect(html).toContain("aria-busy");
  });
  it("Button defaults to type=button so it does not submit accidentally", () => {
    const html = renderToStaticMarkup(<Button>Plain</Button>);
    expect(html).toContain('type="button"');
  });
  it("Alert uses role=alert for errors and role=status otherwise", () => {
    expect(renderToStaticMarkup(<Alert variant="error">Bad</Alert>)).toContain('role="alert"');
    expect(renderToStaticMarkup(<Alert variant="success">Good</Alert>)).toContain('role="status"');
  });
  it("Badge renders its content", () => {
    expect(renderToStaticMarkup(<Badge tone="warning">Unverified</Badge>)).toContain("Unverified");
  });
  it("FormField wires label, id, describedby and invalid state to the control", () => {
    const html = renderToStaticMarkup(
      <FormField id="email" label="Email address" hint="We never share it." error="Email is required.">
        <Input type="email" />
      </FormField>,
    );
    expect(html).toContain('for="email"');
    expect(html).toContain('id="email"');
    expect(html).toContain('id="email-hint"');
    expect(html).toContain('id="email-error"');
    expect(html).toContain("email-hint email-error");
    expect(html).toContain('aria-invalid="true"');
  });
});
