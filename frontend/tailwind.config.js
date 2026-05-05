/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}", "./public/index.html"],
  theme: {
    extend: {
      colors: {
        page: "#F4F4EE",
        card: "#FFFFFF",
        inverted: "#111111",
        highlight: "#FFF4E5",
        surface: "#EBEBE6",
        ink: "#111111",
        subtle: "#CCCCCC",
        accent: "#FF3B00",
        blueink: "#0022FF",
        success: "#00B85C",
        warning: "#FFB800",
        secondary: "#555555",
      },
      fontFamily: {
        heading: ['Outfit', 'sans-serif'],
        sans: ['"IBM Plex Sans"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      boxShadow: {
        brut: "4px 4px 0px #111111",
        brutlg: "8px 8px 0px #111111",
        brutsm: "2px 2px 0px #111111",
      },
      borderRadius: {
        none: "0",
      },
    },
  },
  plugins: [],
};
