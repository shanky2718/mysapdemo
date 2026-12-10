/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        aqua: {
          bg: '#F4F7FA',
          sidebar: '#0B1F35',
          primary: '#0875C9',
          teal: '#00B8A9',
          success: '#159B72',
          warning: '#E8A33B',
          danger: '#D9534F',
          text: '#172B3A',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
