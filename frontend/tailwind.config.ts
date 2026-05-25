import type { Config } from "tailwindcss";

export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Sify brand-adjacent palette (placeholder — swap for actual brand spec).
        sify: {
          ink: "#0B1F3A",
          sea: "#0F62FE",
          mist: "#F4F7FB",
          line: "#DDE5EE",
          ok: "#16A34A",
          warn: "#D97706",
          crit: "#DC2626",
        },
      },
      fontFamily: {
        sans: ['"Inter"', "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
} satisfies Config;
