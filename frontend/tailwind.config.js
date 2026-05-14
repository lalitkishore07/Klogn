/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      colors: {
        void: "#070B14",
        night: "#0B1020",
        ink: "#0f172a",
        mist: "#94a3b8",
        snow: "#e5eef9",
        accent: {
          cyan: "#22d3ee",
          blue: "#60a5fa",
          violet: "#a78bfa",
        },
      },
      boxShadow: {
        glass: "0 24px 80px rgba(0,0,0,0.45)",
        glow: "0 0 0 1px rgba(34,211,238,0.18), 0 0 40px rgba(59,130,246,0.12)",
        "glow-violet": "0 0 0 1px rgba(167,139,250,0.2), 0 0 36px rgba(167,139,250,0.12)",
      },
      backgroundImage: {
        "grid-faint":
          "linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px)",
        "noise-soft":
          "radial-gradient(circle at 20% 20%, rgba(34,211,238,0.12), transparent 32%), radial-gradient(circle at 80% 10%, rgba(167,139,250,0.14), transparent 28%), radial-gradient(circle at 15% 85%, rgba(96,165,250,0.08), transparent 34%)",
      },
      animation: {
        shimmer: "shimmer 1.4s ease-in-out infinite",
        pulseGlow: "pulseGlow 2.2s ease-in-out infinite",
        float: "float 22s ease-in-out infinite",
      },
      keyframes: {
        shimmer: {
          "0%": { transform: "translateX(-120%)" },
          "100%": { transform: "translateX(120%)" },
        },
        pulseGlow: {
          "0%, 100%": { opacity: "0.55", boxShadow: "0 0 0 0 rgba(34,211,238,0.35)" },
          "50%": { opacity: "1", boxShadow: "0 0 0 10px rgba(34,211,238,0)" },
        },
        float: {
          "0%, 100%": { transform: "translate(0,0) scale(1)" },
          "50%": { transform: "translate(-18px,-14px) scale(1.02)" },
        },
      },
    },
  },
  plugins: [],
};
