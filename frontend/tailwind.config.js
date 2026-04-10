/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // 宣纸色系
        'rice-paper': '#F9F8F4',
        'rice-paper-warm': '#F5F3EE',
        'rice-paper-cool': '#F0EFEA',
        
        // 水墨色系
        'ink-black': '#1a1a1a',
        'ink-charcoal': '#2d2d2d',
        'ink-gray': '#4a4a4a',
        'ink-light': '#6b6b6b',
        'ink-faint': '#9a9a9a',
        'ink-mist': '#c4c4c4',
        
        // 传统色彩
        'rouge': '#B85C5C',
        'rouge-light': '#C97A7A',
        'rouge-dark': '#9A4A4A',
        'jade': '#5A8A7A',
        'gold': '#B8A070',
      },
      fontFamily: {
        'serif': ['"Noto Serif SC"', '"Songti SC"', '"STSong"', '"SimSun"', 'Georgia', 'serif'],
        'sans': ['-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', 'Roboto', 'sans-serif'],
      },
      backdropBlur: {
        'xs': '2px',
      },
      animation: {
        'ink-drop': 'inkDrop 2.5s ease-out infinite',
        'ink-spread': 'inkSpread 3s ease-out forwards',
        'float': 'float 6s ease-in-out infinite',
        'shimmer': 'shimmer 2s linear infinite',
      },
      keyframes: {
        inkDrop: {
          '0%': { transform: 'translate(-50%, -50%) scale(0.2)', opacity: '0.7' },
          '50%': { opacity: '0.3' },
          '100%': { transform: 'translate(-50%, -50%) scale(3.5)', opacity: '0' },
        },
        inkSpread: {
          '0%': { transform: 'scale(0.5)', opacity: '0.6' },
          '100%': { transform: 'scale(4)', opacity: '0' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-10px)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
      },
    },
  },
  plugins: [],
}
