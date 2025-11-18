(function applyTheme() {
  const root = document.documentElement;
  const theme = localStorage.theme;
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  root.classList.toggle('dark', theme === 'dark' || (!theme && prefersDark));
})();
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
  if (!('theme' in localStorage)) document.documentElement.classList.toggle('dark');
});
