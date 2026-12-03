/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef4ff',
          100: '#d9e6ff',
          500: '#3b66f5',
          600: '#2952e3',
          700: '#1e3fb8',
        },
      },
    },
  },
  plugins: [],
};
