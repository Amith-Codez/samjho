// @ts-check
/** A small status toast with an optional action, e.g. "Catering changed · Undo". */
import { byId, h, render } from './dom.js';

const SHOW_MS = 6000;
/** @type {number | undefined} */
let timer;

/**
 * @param {string} message
 * @param {{label: string, run: () => void}} [action]
 */
export function toast(message, action) {
  const box = byId('toast');
  window.clearTimeout(timer);
  const button = action ? h('button', { type: 'button', onclick: () => { hide(); action.run(); } }, action.label) : null;
  render(box, h('span', { role: 'status' }, message), button);
  box.hidden = false;
  const later = () => { timer = window.setTimeout(hide, SHOW_MS); };
  box.onmouseenter = () => window.clearTimeout(timer);
  box.onmouseleave = later;
  later();
}

function hide() {
  byId('toast').hidden = true;
}
