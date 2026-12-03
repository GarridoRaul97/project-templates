/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/**/*.{html,ts}'],
  theme: {
    extend: {
      colors: {
        brand: {
          400: '#ef4b53',
          500: '#cf1d25',
          600: '#b40000',
          700: '#8f0000',
        },
        ink: {
          900: '#141417',
          800: '#231f20',
          700: '#2d2729',
        },
      },
      borderRadius: { card: '20px' },
      fontFamily: { sans: ['Poppins', 'ui-sans-serif', 'system-ui', 'sans-serif'] },
      boxShadow: { glow: '0 20px 60px rgba(180, 0, 0, .18)' },
    },
  },
  plugins: [],
};
