import { defineConfig } from "vitest/config";
import path from "path";

export default defineConfig({
  // Components use the automatic JSX runtime (as in Next.js); esbuild must
  // not fall back to the classic runtime, which expects a global React.
  esbuild: { jsx: "automatic" },
  test: { environment: "node", include: ["**/*.test.{ts,tsx}"] },
  resolve: { alias: { "@": path.resolve(__dirname, ".") } },
});
