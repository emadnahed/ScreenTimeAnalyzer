/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: '#1E1E2E',
        surface: '#272635',
        'surface-light': '#2E2D3D',
        accent: '#6C5DD3',
        'accent-light': '#8B7FE8',
        success: '#10B981',
        warning: '#F59E0B',
        error: '#EF4444',
        text: '#FFFFFF',
        muted: '#92929D',
        'muted-light': '#B4B4C0',
        border: '#3A3A4D',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      borderRadius: {
        'xl': '1rem',
        '2xl': '1.5rem',
      },
      boxShadow: {
        'card': '0 4px 6px -1px rgba(0, 0, 0, 0.3), 0 2px 4px -1px rgba(0, 0, 0, 0.2)',
        'card-hover': '0 10px 15px -3px rgba(0, 0, 0, 0.3), 0 4px 6px -2px rgba(0, 0, 0, 0.2)',
      },
    },
  },
  plugins: [],
}
