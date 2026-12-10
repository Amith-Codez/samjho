// @ts-check
/** Read aloud, print or save as PDF, copy a plain-text summary, share, start again. */
import { byId, h, render } from '../dom.js';
import { toast } from '../toast.js';
import { canSpeak, speak, speaking, stopSpeaking } from '../speech.js';
import { statusOf } from '../format.js';
import { chosenQuestions } from './questions.js';

/** @typedef {import('../types.js').Result} Result */

const DISCLAIMER = 'Samjho explains; it does not diagnose. Please go through these results with a doctor.';

/**
 * Plain text to share with family or a doctor.
 * @param {Result} result
 */
export function shareText(result) {
  const lines = result.rows.map((r) => `• ${r.plain_name}: ${r.value} ${r.unit} (${statusOf(r).text}; report range ${r.range_text || 'not printed'})`);
  const questions = chosenQuestions().map((q) => `? ${q}`);
  return ['My lab report, explained by Samjho', '', result.summary.sentence, '', ...lines, '', 'Questions for my doctor:', ...questions, '', DISCLAIMER].join('\n');
}

/** @param {Result} result */
function spoken(result) {
  const outside = result.rows.filter((r) => r.status !== 'within');
  const parts = outside.map((r) => `${r.plain_name}: ${r.value} ${r.unit}. ${statusOf(r).text}. ${r.explanation.what}`);
  return [result.summary.sentence, ...parts].join(' ');
}

/**
 * @param {HTMLElement} button
 * @param {Result} result
 */
function toggleSpeech(button, result) {
  /** @param {boolean} on */
  const set = (on) => { button.setAttribute('aria-pressed', String(on)); button.lastChild && (button.lastChild.textContent = on ? 'Stop reading' : 'Read aloud'); };
  if (speaking()) { stopSpeaking(); set(false); return; }
  set(true);
  speak(spoken(result), result.lang, () => set(false));
}

/** @param {string} text */
async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast('Copied. Paste it into a message or note.');
  } catch {
    toast('Copying is blocked in this browser. Try Print instead.');
  }
}

/** @param {string} text */
async function share(text) {
  try {
    await navigator.share({ title: 'My lab report, explained', text });
  } catch (err) {
    if (!(err instanceof DOMException && err.name === 'AbortError')) await copy(text);
  }
}

/**
 * @param {Result} result
 * @param {() => void} restart
 */
export function renderActions(result, restart) {
  const read = canSpeak() ? h('button', { class: 'btn btn-sm', type: 'button', 'aria-pressed': 'false' }, h('span', { 'aria-hidden': 'true' }, '🔊 '), h('span', {}, 'Read aloud')) : null;
  read?.addEventListener('click', () => toggleSpeech(read, result));
  const canShare = typeof navigator.share === 'function';
  render(byId('actions'),
    read,
    h('button', { class: 'btn btn-sm', type: 'button', onclick: () => window.print() }, 'Print or save as PDF'),
    h('button', { class: 'btn btn-sm', type: 'button', onclick: () => copy(shareText(result)) }, 'Copy summary'),
    canShare ? h('button', { class: 'btn btn-sm', type: 'button', onclick: () => share(shareText(result)) }, 'Share') : null,
    h('button', { class: 'btn btn-sm btn-quiet', type: 'button', onclick: restart }, 'Edit values'));
}
