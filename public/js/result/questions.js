// @ts-check
/** Neutral questions to take to the doctor: tick the ones you want, add your own, copy them. */
import { byId, h, render, announce } from '../dom.js';
import { state } from '../state.js';

/**
 * @param {string} text
 * @param {number} index
 * @param {string} lang
 */
const item = (text, index, lang) => h('li', {}, h('label', {},
  h('input', { type: 'checkbox', checked: true, 'data-q': index }), h('span', { lang }, text)));

/** @returns {string[]} the questions the user kept ticked */
export function chosenQuestions() {
  const boxes = /** @type {HTMLInputElement[]} */ ([...byId('questions').querySelectorAll('input[type="checkbox"]')]);
  return boxes.filter((b) => b.checked).map((b) => b.closest('label')?.textContent ?? '').filter(Boolean);
}

/** @param {SubmitEvent} event */
function addOwn(event) {
  event.preventDefault();
  const input = /** @type {HTMLInputElement} */ (byId('own-q'));
  const text = input.value.trim().slice(0, 200);
  if (!text) return;
  state.questions.push(text);
  byId('q-list').append(item(text, state.questions.length - 1, 'en'));
  input.value = '';
  announce('Question added.');
}

/**
 * @param {string[]} questions
 * @param {string} lang
 */
export function renderQuestions(questions, lang) {
  state.questions = [...questions];
  render(byId('questions'),
    h('h2', { id: 'questions-title' }, 'Questions for your doctor'),
    h('p', { class: 'muted' }, 'Neutral questions based on your results. Untick any you don\'t need, or add your own.'),
    h('ul', { class: 'q-list', id: 'q-list' }, questions.map((q, i) => item(q, i, lang))),
    h('form', { class: 'q-add no-print', onsubmit: /** @type {EventListener} */ (addOwn) },
      h('label', { for: 'own-q', class: 'sr-only' }, 'Your own question'),
      h('input', { id: 'own-q', type: 'text', maxlength: 200, placeholder: 'Add your own question', autocomplete: 'off' }),
      h('button', { class: 'btn btn-sm', type: 'submit' }, 'Add')));
}

/**
 * @param {{term: string, meaning: string}[]} terms
 */
export function renderTerms(terms) {
  render(byId('terms'),
    h('h2', { id: 'terms-title' }, 'Words on your report'),
    h('p', { class: 'muted' }, 'Units and short forms, decoded.'),
    h('dl', { class: 'term-list' }, terms.map((t) => h('div', {}, h('dt', {}, t.term), h('dd', {}, t.meaning)))));
}
