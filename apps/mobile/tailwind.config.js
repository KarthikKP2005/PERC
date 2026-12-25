/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./App.{js,jsx,ts,tsx}', './src/**/*.{js,jsx,ts,tsx}'],
  presets: [require('nativewind/preset')],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f2f1ff',
          100: '#e5e3ff',
          200: '#ccc8ff',
          500: '#5b5ce6',
          600: '#4640d4',
          700: '#352fb0',
          800: '#262080',
        },
        navy: {
          700: '#1e326b',
          800: '#172554',
          900: '#0f1b3d',
        },
        violet: {
          50: '#f5f3ff',
          100: '#ede9fe',
          200: '#ddd6fe',
          500: '#7c3aed',
          600: '#6d28d9',
          700: '#5b21b6',
        },
        surface: '#f6f7fb',
      },
    },
  },
  plugins: [],
};
