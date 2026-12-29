/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cyberpink: "#ff00aa",
        darkbg: "#0a0a0f",
        fundo: "#070710",
        cartao: "#0b0b15",
        balao: "#1a1a2e",
        roxo: "#9201CB",
        ciano: "#34EDF3",
      },
    },
  },
  plugins: [],
}
