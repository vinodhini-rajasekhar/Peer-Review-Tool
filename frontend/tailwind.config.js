/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Medical / clinical palette: trust, clarity, professionalism
        medical: {
          navy: '#0f4c81',      // primary header, trust
          navyLight: '#1e5f8a',
          teal: '#0d9488',      // health, primary actions
          tealLight: '#14b8a6',
          green: '#059669',    // success, positive
          greenLight: '#10b981',
          slate: '#334155',    // body text
          slateLight: '#64748b',
          paper: '#f8fafc',    // card background
          paperAlt: '#f1f5f9',
          border: '#e2e8f0',
        },
        primary: {
          50: '#f0f9ff',
          100: '#e0f2fe',
          200: '#bae6fd',
          300: '#7dd3fc',
          400: '#38bdf8',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
          800: '#075985',
          900: '#0c4a6e',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        'medical': '0 1px 3px 0 rgb(15 76 129 / 0.08), 0 1px 2px -1px rgb(15 76 129 / 0.08)',
        'medical-lg': '0 4px 6px -1px rgb(15 76 129 / 0.1), 0 2px 4px -2px rgb(15 76 129 / 0.1)',
      },
    },
  },
  plugins: [],
}
