import type { Config } from "tailwindcss";

/**
 * AgriFlow design tokens (Phase 1 PR-B).
 * Single source of truth: CSS custom properties in app/globals.css.
 * Components must use these semantic utilities, never scattered hex values.
 * See docs/design/DESIGN-SYSTEM.md.
 */
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./features/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}", "./services/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: { DEFAULT: "rgb(var(--color-forest) / <alpha-value>)", dark: "rgb(var(--color-forest-dark) / <alpha-value>)" },
        field: { DEFAULT: "rgb(var(--color-field) / <alpha-value>)", dark: "rgb(var(--color-field-dark) / <alpha-value>)", light: "rgb(var(--color-field-light) / <alpha-value>)" },
        gold: { DEFAULT: "rgb(var(--color-gold) / <alpha-value>)", dark: "rgb(var(--color-gold-dark) / <alpha-value>)" },
        maize: "rgb(var(--color-maize) / <alpha-value>)",
        background: "rgb(var(--color-background) / <alpha-value>)",
        surface: "rgb(var(--color-surface) / <alpha-value>)",
        ink: "rgb(var(--color-ink) / <alpha-value>)",
        muted: "rgb(var(--color-muted) / <alpha-value>)",
        inksoft: "rgb(var(--color-ink-soft) / <alpha-value>)",
        line: "rgb(var(--color-border) / <alpha-value>)",
        success: { DEFAULT: "rgb(var(--color-success) / <alpha-value>)", bg: "rgb(var(--color-success-bg) / <alpha-value>)" },
        warning: { DEFAULT: "rgb(var(--color-warning) / <alpha-value>)", bg: "rgb(var(--color-warning-bg) / <alpha-value>)" },
        danger: { DEFAULT: "rgb(var(--color-danger) / <alpha-value>)", bg: "rgb(var(--color-danger-bg) / <alpha-value>)" },
        info: { DEFAULT: "rgb(var(--color-info) / <alpha-value>)", bg: "rgb(var(--color-info-bg) / <alpha-value>)" },
      },
      boxShadow: {
        card: "0 1px 2px rgb(32 43 36 / 0.06), 0 1px 3px rgb(32 43 36 / 0.04)",
        popover: "0 12px 32px rgb(32 43 36 / 0.16), 0 2px 8px rgb(32 43 36 / 0.10)",
      },
      fontFamily: {
        sans: ["ui-sans-serif", "system-ui", "Segoe UI", "Roboto", "Helvetica Neue", "Arial", "sans-serif"],
      },
    },
  },
  plugins: [],
};
export default config;

