/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    "./src/pages/*.html",
    "./src/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          500: '#4F7CFF',
          600: '#3F63E0',
        },
        success: {
          500: '#22C55E',
        },
        danger: {
          500: '#EF4444',
        },
        // surface/text pull from CSS custom properties (see input.css) so the
        // same token names resolve to light or dark values depending on the
        // .dark class on <html> — rgb(... / <alpha-value>) keeps opacity
        // modifiers like bg-surface-border/60 working under that scheme.
        surface: {
          base: 'rgb(var(--color-surface-base) / <alpha-value>)',
          raised: 'rgb(var(--color-surface-raised) / <alpha-value>)',
          border: 'rgb(var(--color-surface-border) / <alpha-value>)',
        },
        text: {
          primary: 'rgb(var(--color-text-primary) / <alpha-value>)',
          muted: 'rgb(var(--color-text-muted) / <alpha-value>)',
        },
      },
      fontFamily: {
        sans: ['ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      keyframes: {
        'rec-pulse': {
          '0%, 100%': { opacity: '1', transform: 'scale(1)' },
          '50%': { opacity: '0.4', transform: 'scale(0.85)' },
        },
        'fade-in': {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        'modal-in': {
          '0%': { opacity: '0', transform: 'scale(0.96)' },
          '100%': { opacity: '1', transform: 'scale(1)' },
        },
        'toast-in': {
          '0%': { opacity: '0', transform: 'translateY(0.5rem)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        'rec-pulse': 'rec-pulse 1.4s ease-in-out infinite',
        'fade-in': 'fade-in 0.35s ease-out',
        'modal-in': 'modal-in 0.15s ease-out',
        'toast-in': 'toast-in 0.2s ease-out',
      },
    },
  },
  plugins: [],
};
