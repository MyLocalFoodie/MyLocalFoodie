/** @type {import('tailwindcss').Config} */
module.exports = {
  // Dark mode follows the .dark class, which static/js/ui/theme_pref.js sets
  darkMode: 'selector',
  content: [
    "./templates/**/*.html",
    "./static/js/**/*.js",
    "./app/**/*.py",
  ],
  safelist: [
    'max-w-sm',
    'max-w-lg',
    'max-w-3xl',
    'max-w-4xl',
    'max-w-5xl',
    'max-w-6xl',
    'max-w-7xl',
    'max-w-8xl',
    'opacity-0',
    'opacity-100',
    'scale-95',
    'scale-100',
    'pr-40',
    'z-[1100]',
  ],
  theme: {
    extend: {
      maxWidth: {
        '8xl': '1600px',
      },
      fontFamily: {
        roboto: ['Roboto', 'sans-serif'],
        playfair: ['Playfair Display', 'serif'],
      },
      colors: {
        // Custom color palette from existing CSS
        coral: {
          DEFAULT: '#D97D54',
          light: '#ff5249e6',
        },
        yellow: {
          DEFAULT: '#fab700',
          dark: '#c89200',
        },
      },
    },
  },
  plugins: [],
  // Disable preflight if you have custom global styles you want to preserve
  // corePlugins: {
  //   preflight: false,
  // }
}
