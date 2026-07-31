/** @type {import('tailwindcss').Config} */
// =============================================================================
// tailwind.config.js — WasteEye Design Tokens
// Font changed to Inter across all weights.
// =============================================================================

module.exports = {
  content: [
    "./templates/**/*.html",
    "./static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        primary:            "#13EC5B",
        secondary:          "#2C883C",
        tertiary:           "#FFC091",
        neutral:            "#6f7a6d",
        surface:            "#F4F6F1",
        "surface-card":     "#FFFFFF",
        "tag-recyclable":       "#D1FAE5",
        "tag-recyclable-text":  "#065F46",
        "tag-nonrecyclable":    "#FEE2E2",
        "tag-nonrecyclable-text": "#991B1B",
        "tag-organic":          "#FEF9C3",
        "tag-organic-text":     "#854D0E",
      },
      // Inter for everything — both display and body
      fontFamily: {
        display: ["'Inter'", "sans-serif"],
        body:    ["'Inter'", "sans-serif"],
      },
      borderRadius: {
        "xl":  "0.875rem",
        "2xl": "1.25rem",
        "3xl": "1.75rem",
      },
      boxShadow: {
        "card":       "0 1px 4px rgba(0,0,0,0.06), 0 4px 16px rgba(0,0,0,0.04)",
        "card-hover": "0 4px 12px rgba(0,0,0,0.10), 0 8px 24px rgba(0,0,0,0.06)",
      },
    },
  },
  plugins: [],
}