// @ts-check
/** Step 2: an editable table of what we read, so the user confirms every value before we explain. */
import { byId, h, render, announce } from './dom.js';

/** @typedef {import('./types.js').Row} Row */

const FIELDS = /** @type {const} */ (['name', 'value', 'unit', 'range_text', 'flag']);
const LABELS = { name: 'Test name', value: 'Result', unit: 'Unit', range_text: 'Reference range', flag: 'Flag' };
const METHODS = {
  'pdf-text': 'Read from your PDF by code. No AI saw it.',
  text: 'Read from your text by code. No AI saw it.',
  ai: 'Read by AI from your file. Please check every value carefully.',
  typed: 'Type each test exactly as printed on your report.',
  sample: 'This is a sample report. Edit anything to see how Samjho responds.',
};
const EMPTY = { name: '', value: '', unit: '', range_text: '', flag: '' };
const MAX = { name: 80, value: 30, unit: 40, range_text: 80, flag: 40 }; // the same limits as the server
const WORDS = /^(positive|negative|reactive|non[- ]?reactive|nil|absent|present|trace|detected|not detected|[+]{1,3})$/i;

/**
 * A row's problem in words, or ''. A number range needs a number result.
 * @param {Row} row
 */
function problemOf(row) {
  if (!row.name || !row.value) return 'Each test needs a name and a result.';
  const numeric = /\d/.test(row.range_text);
  if (numeric && !/\d/.test(row.value) && !WORDS.test(row.value)) return `The result for ${row.name} should be a number.`;
  return '';
}

/**
 * @param {Row} row
 * @param {number} index
 */
function rowEl(row, index) {
  const cells = FIELDS.map((field) => h('td', {},
    h('input', { type: 'text', value: row[field], 'data-field': field, maxlength: MAX[field],
      'aria-label': `${LABELS[field]}, row ${index + 1}`, autocomplete: 'off', spellcheck: 'false' })));
  const remove = h('button', { type: 'button', class: 'remove', 'aria-label': `Remove row ${index + 1}`,
    onclick: () => removeRow(/** @type {HTMLElement} */ (remove.closest('tr'))) }, '✕');
  return h('tr', {}, cells, h('td', {}, remove));
}

/** @param {HTMLElement} tr */
function removeRow(tr) {
  const next = /** @type {HTMLElement | null} */ (tr.nextElementSibling ?? tr.previousElementSibling);
  tr.remove();
  renumber();
  announce('Row removed.');
  (next?.querySelector('input') ?? byId('add-row')).focus();
}

/** Keep every label's row number true after rows are added or removed. */
function renumber() {
  byId('rows').querySelectorAll('tr').forEach((tr, i) => {
    for (const input of tr.querySelectorAll('input')) {
      const field = /** @type {keyof typeof LABELS} */ (/** @type {HTMLElement} */ (input).dataset.field);
      input.setAttribute('aria-label', `${LABELS[field]}, row ${i + 1}`);
    }
    tr.querySelector('.remove')?.setAttribute('aria-label', `Remove row ${i + 1}`);
  });
}

/**
 * Lines that looked like results but couldn't be read: one tap adds each as a row to fix by hand.
 * @param {string[]} lines
 */
function renderSkipped(lines) {
  const box = byId('skipped');
  if (!lines.length) { render(box); box.hidden = true; return; }
  box.hidden = false;
  render(box, h('p', { class: 'skipped-title' }, `We couldn't read ${lines.length} line${lines.length === 1 ? '' : 's'}. Add any that are tests:`),
    h('ul', {}, lines.map((line) => {
      const add = h('button', { type: 'button', class: 'btn btn-sm', onclick: () => { addRow({ ...EMPTY, name: line.slice(0, 80) }); add.closest('li')?.remove(); } }, 'Add as a test');
      return h('li', {}, h('code', {}, line), add);
    })));
}

/**
 * Fill the table and describe how the rows were read.
 * @param {Row[]} rows
 * @param {string} method
 * @param {string[]} [notes]
 * @param {string[]} [skipped]
 */
export function fillReview(rows, method, notes = [], skipped = []) {
  render(byId('rows'), rows.map(rowEl));
  renderSkipped(skipped);
  render(byId('method'), METHODS[/** @type {'text'} */ (method)] ?? METHODS.typed, ...notes.map((n) => ` ${n}`));
  byId('check-error').textContent = '';
}

/**
 * Add a row (empty unless given) and focus its first cell.
 * @param {Row} [row]
 */
export function addRow(row = EMPTY) {
  const body = byId('rows');
  const tr = rowEl(row, body.children.length);
  body.append(tr);
  renumber();
  tr.querySelector('input')?.focus();
}

/**
 * Clear a row's error marks, then mark one field as invalid (described by the error message).
 * @param {HTMLInputElement[]} inputs
 * @param {string | null} field
 * @returns {HTMLInputElement | null}
 */
function mark(inputs, field) {
  for (const input of inputs) { input.removeAttribute('aria-invalid'); input.removeAttribute('aria-describedby'); }
  const cell = inputs.find((i) => i.dataset.field === field) ?? null;
  cell?.setAttribute('aria-invalid', 'true');
  cell?.setAttribute('aria-describedby', 'check-error');
  return cell;
}

/**
 * Read the table back. Empty rows are skipped; a row with a problem is flagged and explained.
 * @returns {{rows: Row[], invalid: HTMLInputElement | null, message: string}}
 */
export function readReview() {
  /** @type {Row[]} */
  const rows = [];
  let invalid = null;
  let message = '';
  for (const tr of byId('rows').querySelectorAll('tr')) {
    const inputs = /** @type {HTMLInputElement[]} */ ([...tr.querySelectorAll('input')]);
    const row = /** @type {Row} */ (Object.fromEntries(inputs.map((i) => [i.dataset.field, i.value.trim()])));
    if (!row.name && !row.value) { mark(inputs, null); continue; }
    const problem = problemOf(row);
    const cell = problem ? mark(inputs, row.name ? 'value' : 'name') : mark(inputs, null);
    if (cell && !invalid) { invalid = cell; message = problem; }
    rows.push(row);
  }
  return { rows, invalid, message };
}
