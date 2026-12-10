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

/**
 * @param {Row} row
 * @param {number} index
 */
function rowEl(row, index) {
  const cells = FIELDS.map((field) => h('td', {},
    h('input', { type: 'text', value: row[field], 'data-field': field, maxlength: field === 'name' ? 80 : 40,
      'aria-label': `${LABELS[field]}, row ${index + 1}`, autocomplete: 'off', spellcheck: 'false' })));
  const remove = h('button', { type: 'button', class: 'remove', 'aria-label': `Remove row ${index + 1}`,
    onclick: () => removeRow(/** @type {HTMLElement} */ (remove.closest('tr'))) }, '✕');
  return h('tr', {}, cells, h('td', {}, remove));
}

/** @param {HTMLElement} tr */
function removeRow(tr) {
  const next = /** @type {HTMLElement | null} */ (tr.nextElementSibling ?? tr.previousElementSibling);
  tr.remove();
  announce('Row removed.');
  (next?.querySelector('input') ?? byId('add-row')).focus();
}

/**
 * Fill the table and describe how the rows were read.
 * @param {Row[]} rows
 * @param {string} method
 * @param {string[]} [notes]
 */
export function fillReview(rows, method, notes = []) {
  render(byId('rows'), rows.map(rowEl));
  render(byId('method'), METHODS[/** @type {'text'} */ (method)] ?? METHODS.typed, ...notes.map((n) => ` ${n}`));
  byId('check-error').textContent = '';
}

/** Add an empty row and focus its first cell. */
export function addRow() {
  const body = byId('rows');
  const tr = rowEl(EMPTY, body.children.length);
  body.append(tr);
  tr.querySelector('input')?.focus();
}

/**
 * Read the table back. Rows with neither name nor result are skipped; half-filled ones are flagged.
 * @returns {{rows: Row[], invalid: HTMLInputElement | null}}
 */
export function readReview() {
  /** @type {Row[]} */
  const rows = [];
  let invalid = null;
  for (const tr of byId('rows').querySelectorAll('tr')) {
    const inputs = /** @type {HTMLInputElement[]} */ ([...tr.querySelectorAll('input')]);
    const row = /** @type {Row} */ (Object.fromEntries(inputs.map((i) => [i.dataset.field, i.value.trim()])));
    for (const input of inputs) input.removeAttribute('aria-invalid');
    if (!row.name && !row.value) continue;
    const missing = inputs.find((i) => (i.dataset.field === 'name' || i.dataset.field === 'value') && !i.value.trim());
    if (missing) { missing.setAttribute('aria-invalid', 'true'); invalid ??= missing; }
    rows.push(row);
  }
  return { rows, invalid };
}
