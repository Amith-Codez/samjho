// @ts-check
/** Larger-text toggle for readers who need it; remembered on this device only. */
import { byId } from './dom.js';

const KEY = 'samjho.size';

/** @param {boolean} large */
function apply(large) {
  if (large) document.documentElement.dataset.size = 'large';
  else delete document.documentElement.dataset.size;
  const button = byId('size');
  button.setAttribute('aria-pressed', String(large));
  button.setAttribute('aria-label', large ? 'Use normal text size' : 'Use larger text');
}

/** Apply a saved choice and wire the toggle. */
export function initSize() {
  let saved = false;
  try { saved = localStorage.getItem(KEY) === 'large'; } catch { /* storage blocked */ }
  apply(saved);
  byId('size').addEventListener('click', () => {
    const large = document.documentElement.dataset.size !== 'large';
    apply(large);
    try { localStorage.setItem(KEY, large ? 'large' : 'normal'); } catch { /* applied, not remembered */ }
  });
}
