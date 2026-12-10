// @ts-check
/** A calm, staged progress message while a report is being read, so waiting never feels stuck. */
import { byId } from './dom.js';

const STEP_MS = 1200;

/**
 * Show messages one after another until stopped.
 * @param {string[]} messages
 * @returns {() => void} stop
 */
export function startBusy(messages) {
  const box = byId('busy');
  const text = byId('busy-text');
  let at = 0;
  text.textContent = messages[0];
  box.hidden = false;
  const timer = window.setInterval(() => {
    at = Math.min(at + 1, messages.length - 1);
    text.textContent = messages[at];
  }, STEP_MS);
  return () => { window.clearInterval(timer); box.hidden = true; };
}
