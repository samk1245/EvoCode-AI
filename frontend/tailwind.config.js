/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', 'system-ui', 'sans-serif'],
        heading: ['"Space Grotesk"', '"Inter"', 'sans-serif'],
        display: ['"Sora"', '"Space Grotesk"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      colors: {
        obsidian: {
          950: '#040a07',
          900: '#07120d',
          850: '#0c1c15',
          800: '#12261d',
        },
        brand: {
          mint: '#6ee7b7',
          emerald: '#10b981',
          forest: '#047857',
          pine: '#064e3b',
          teal: '#14b8a6',
          cyan: '#10b981',
        },
      },
      boxShadow: {
        'glass': '0 12px 40px -12px rgba(2, 16, 10, 0.55), inset 0 1px 0 0 rgba(167, 243, 208, 0.08)',
        'glass-light': '0 10px 30px -10px rgba(6, 78, 59, 0.08), inset 0 1px 0 0 rgba(255,255,255,0.9)',
        'card-3d': '0 24px 54px -18px rgba(16, 185, 129, 0.24), 0 8px 24px -8px rgba(4, 120, 87, 0.2)',
      },
    },
  },
  plugins: [],
};
