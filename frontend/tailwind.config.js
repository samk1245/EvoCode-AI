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
          950: '#050814',
          900: '#0a0f1f',
          850: '#10172b',
          800: '#16203a',
        },
        brand: {
          cyan: '#06b6d4',
          blue: '#3b82f6',
          violet: '#7c3aed',
          indigo: '#6366f1',
          emerald: '#10b981',
        },
      },
      boxShadow: {
        'glass': '0 12px 40px -12px rgba(2, 6, 23, 0.55), inset 0 1px 0 0 rgba(255,255,255,0.06)',
        'glass-light': '0 10px 30px -10px rgba(15, 23, 42, 0.1), inset 0 1px 0 0 rgba(255,255,255,0.8)',
        'card-3d': '0 24px 54px -18px rgba(6, 182, 212, 0.22), 0 8px 24px -8px rgba(124, 58, 237, 0.16)',
      },
    },
  },
  plugins: [],
};
