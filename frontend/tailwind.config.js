/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#18202a",
        panel: "#f7f8fa",
        line: "#d7dce2",
        accent: "#0f766e"
      }
    }
  },
  plugins: []
};
