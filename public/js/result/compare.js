// @ts-check
/** Compare this report with an earlier one: matched by test and unit, described without judgement. */
import { byId, h, render, announce } from '../dom.js';
import { postJSON, ApiError } from '../api.js';
import { readText } from '../input.js';
import { state } from '../state.js';

/** @typedef {import('../types.js').Comparison} Comparison */
/** @typedef {import('../types.js').Row} Row */

const ARROWS = { up: '↑ went up', down: '↓ went down', same: '= no change', not_compared: '– not compared' };

/** @param {import('../types.js').Change} c */
function changeRow(c) {
  const delta = c.delta === null || c.delta === 0 ? '' : ` by ${Math.abs(c.delta)} ${c.unit}`;
  return h('tr', {},
    h('th', { scope: 'row' }, c.name),
    h('td', {}, c.before),
    h('td', {}, c.after),
    h('td', {}, h('span', { class: 'dir' }, ARROWS[c.direction]), delta, c.note ? h('span', { class: 'muted' }, ` ${c.note}`) : null));
}

/** @param {string | null} iso */
const day = (iso) => (iso ? ` · ${new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}` : '');

/** @param {Comparison} result */
function table(result) {
  const extra = [
    result.only_earlier.length ? `Only on the earlier report: ${result.only_earlier.join(', ')}.` : '',
    result.only_later.length ? `Only on this report: ${result.only_later.join(', ')}.` : '',
  ].filter(Boolean);
  return [
    h('div', { class: 'table-wrap', tabindex: 0, role: 'region', 'aria-label': 'Comparison table, scrolls sideways' }, h('table', { class: 'compare-table' },
      h('caption', { class: 'sr-only' }, 'Changes between the two reports'),
      h('thead', {}, h('tr', {}, ['Test', `Earlier${day(result.earlier_on)}`, `Now${day(result.later_on)}`, 'Change'].map((t) => h('th', { scope: 'col' }, t)))),
      h('tbody', {}, result.changes.map(changeRow)))),
    ...extra.map((t) => h('p', { class: 'muted' }, t)),
    h('p', { class: 'muted' }, 'A change between reports is not a diagnosis. Your doctor can tell you whether it matters for you.'),
  ];
}

/**
 * @param {Row[]} later
 * @param {{rows: Row[], taken_on: string | null}} earlier
 */
async function run(later, earlier) {
  const out = byId('compare-out');
  try {
    /** @type {Comparison} */
    const result = await postJSON('/api/compare', { earlier, later: { rows: later, taken_on: state.takenOn } });
    render(out, result.changes.length ? table(result) : h('p', {}, 'No tests with the same name and unit appear on both reports.'));
    announce(`Compared ${result.changes.length} tests.`);
  } catch (err) {
    render(out, h('p', { class: 'form-error' }, err instanceof ApiError ? err.message : 'Could not compare.'));
  }
}

/** @param {Row[]} later */
async function fromForm(later) {
  const text = /** @type {HTMLTextAreaElement} */ (byId('earlier-text')).value.trim();
  const date = /** @type {HTMLInputElement} */ (byId('earlier-date')).value || null;
  if (!text) { render(byId('compare-out'), h('p', { class: 'form-error' }, 'Paste the earlier report first.')); return; }
  try {
    const read = await readText(text);
    await run(later, { rows: read.rows, taken_on: date });
  } catch (err) {
    render(byId('compare-out'), h('p', { class: 'form-error' }, err instanceof ApiError ? err.message : 'Could not read that.'));
  }
}

/** @param {Row[]} later the rows of the report being explained */
export function renderCompare(later) {
  const section = byId('compare');
  section.hidden = false;
  render(section,
    h('h2', { id: 'compare-title' }, 'Compare with an earlier report'),
    h('p', { class: 'muted' }, 'Tests are matched by name and unit. Different units are never compared.'),
    state.earlier ? null : h('div', { class: 'compare-form no-print' },
      h('label', {}, 'Earlier report text', h('textarea', { id: 'earlier-text', rows: 3, spellcheck: 'false' })),
      h('label', {}, 'Date of that report', h('input', { id: 'earlier-date', type: 'date' })),
      h('button', { class: 'btn btn-sm', type: 'button', onclick: () => fromForm(later) }, 'Compare')),
    h('div', { id: 'compare-out', 'aria-live': 'polite' }));
  if (state.earlier) void run(later, state.earlier);
}
