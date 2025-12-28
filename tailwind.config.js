/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.{html,js}",
    "./static/**/*.{js,css}",
  ],
  theme: {
    extend: {
      colors: {
        // BatStateU Official Colors - Redesigned for Better Appearance
        'batstateU': {
          'primary': '#1F2937',      // Dark Gray Primary
          'primary-light': '#374151', // Medium Gray
          'accent': '#0088CB',       // Blue (Primary Action)
          'accent-light': '#E3F2FD', // Light Blue Background
          'secondary': '#ED1B2F',    // Red (Accent only)
          'secondary-light': '#FDF0F1', // Light Red Background
        },
        // Semantic Colors
        'success': '#22c55e',
        'warning': '#f59e0b',
        'danger': '#ef4444',
        'info': '#0088CB',
        'pending': '#8b5cf6',
        'neutral': {
          'light': '#F9FAFB',
          'lighter': '#F3F4F6',
          'dark': '#374151',
          'darker': '#1F2937',
        }
      },
      fontFamily: {
        sans: ['Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        'card': '0 1px 3px rgba(0,0,0,0.1)',
        'hover': '0 10px 25px rgba(0,0,0,0.1)',
      },
      animation: {
        'pulse-soft': 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'slide-in': 'slideIn 0.3s ease-out',
      },
      keyframes: {
        slideIn: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        }
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
  ],
}
