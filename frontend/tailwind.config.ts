import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        heading: ['"Outfit"', "system-ui", "sans-serif"],
        body: ['"Figtree"', "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "monospace"],
      },
      colors: {
        coral: { DEFAULT: "#FF6B35", light: "#FF8A5C", dark: "#E85A28" },
        surface: {
          DEFAULT: "var(--surface)",
          raised: "var(--surface-raised)",
          sunken: "var(--surface-sunken)",
        },
        interview: {
          DEFAULT: "var(--interview-accent)",
          surface: "var(--interview-surface)",
          muted: "var(--interview-muted)",
        },
        coach: {
          DEFAULT: "var(--coach-accent)",
          surface: "var(--coach-surface)",
          muted: "var(--coach-muted)",
        },
        stage: {
          a: "#6366F1",
          b: "#8B5CF6",
          c: "#F43F5E",
        },
      },
      borderRadius: {
        "2xl": "1rem",
        "3xl": "1.25rem",
      },
      boxShadow: {
        glow: "0 0 20px var(--coach-accent-glow)",
        "glow-interview": "0 0 20px var(--interview-accent-glow)",
        soft: "0 2px 20px rgba(0,0,0,0.06)",
        "soft-lg": "0 4px 30px rgba(0,0,0,0.08)",
      },
      animation: {
        "pulse-slow": "pulse 3s ease-in-out infinite",
        "dot-bounce": "dotBounce 1.4s ease-in-out infinite",
        "glow-pulse": "glowPulse 2s ease-in-out infinite",
        "slide-up": "slideUp 0.3s ease-out",
        "fade-in": "fadeIn 0.4s ease-out",
      },
      keyframes: {
        dotBounce: {
          "0%, 80%, 100%": { transform: "scale(0.6)", opacity: "0.4" },
          "40%": { transform: "scale(1)", opacity: "1" },
        },
        glowPulse: {
          "0%, 100%": { boxShadow: "0 0 0px var(--coach-accent-glow)" },
          "50%": { boxShadow: "0 0 24px var(--coach-accent-glow)" },
        },
        slideUp: {
          "0%": { transform: "translateY(8px)", opacity: "0" },
          "100%": { transform: "translateY(0)", opacity: "1" },
        },
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
      },
    },
  },
  plugins: [],
} satisfies Config;
