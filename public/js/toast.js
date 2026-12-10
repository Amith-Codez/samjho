// @ts-check
/** A short visual confirmation. Screen readers hear the same words through the page's live region. */
import { byId, announce } from './dom.js';

const SHOW_MS = 6000;
/** @type {number | undefined} */
let timer;

/** @param {string} message */
export function toast(message) {
  const box = byId('toast');
  window.clearTimeout(timer);
  box.textContent = message;
  box.hidden = false;
  announce(message);
  timer = window.setTimeout(() => { box.hidden = true; }, SHOW_MS);
}
