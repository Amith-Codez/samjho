// @ts-check
/** Light/dark theme toggle that follows the system until the user chooses, then remembers. */
import { byId } from './dom.js';

const KEY = 'samjho.theme';

const isDark = () => (document.documentElement.dataset.theme ?? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')) === 'dark';

function label() {
  const button = byId('theme');
  const dark = isDark();
  button.setAttribute('aria-label', 'Dark theme'); // a toggle keeps one name; aria-pressed says its state
  button.setAttribute('aria-pressed', String(dark));
}

/** Apply a saved choice and wire the toggle. */
export function initTheme() {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved === 'light' || saved === 'dark') document.documentElement.dataset.theme = saved;
  } catch { /* storage blocked: follow the system */ }
  label();
  byId('theme').addEventListener('click', () => {
    const next = isDark() ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem(KEY, next); } catch { /* not remembered, still applied */ }
    label();
  });
}
