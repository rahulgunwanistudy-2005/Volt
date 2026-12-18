class Theme {
  dark = $state(false);
  init() {
    let stored: string | null = null;
    try { stored = localStorage.getItem('volt-theme'); } catch { /* Private windows can block storage. */ }
    this.set(stored ? stored === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches, false);
  }
  set(dark: boolean, remember = true) {
    this.dark = dark;
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    if (remember) try { localStorage.setItem('volt-theme', dark ? 'dark' : 'light'); } catch { /* Not essential. */ }
  }
}
export const theme = new Theme();
