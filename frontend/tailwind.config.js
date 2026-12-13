/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: {
          DEFAULT: "#0d2818",
          light: "#163d26",
        },
        emeraldBrand: {
          DEFAULT: "#52b788",
          hover: "#40916c",
        },
      },
    },
  },
  plugins: [],
};
