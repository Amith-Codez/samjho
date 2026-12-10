// @ts-check
/** One card per test: value, status in words and symbol, the report's range, and the explanation. */
import { byId, h, render, announce } from '../dom.js';
import { statusOf } from '../format.js';
import { rangeBar } from './rangebar.js';

/** @typedef {import('../types.js').Analysed} Analysed */

const FILTERS = [['all', 'All'], ['outside', 'Outside range'], ['within', 'Within range'], ['no_range', 'No range']];
const OUTSIDE = new Set(['above', 'below', 'different']);

/** @param {Analysed} row */
const group = (row) => (OUTSIDE.has(row.status) ? 'outside' : row.status);

/**
 * @param {Analysed} row
 * @param {string} lang
 */
function explanation(row, lang) {
  const e = row.explanation;
  return h('details', { class: 'explain' },
    h('summary', {}, `What is ${row.plain_name}?`),
    h('p', { lang }, e.what),
    e.why ? h('p', { lang }, e.why) : null,
    h('p', { class: 'source' },
      e.ai_written ? h('span', { class: 'badge ai' }, 'AI-written · safety-checked') : null,
      e.source_url ? h('a', { href: e.source_url, target: '_blank', rel: 'noopener noreferrer' }, `Source: ${e.source}`) : `Source: ${e.source}`));
}

/**
 * @param {Analysed} row
 * @param {string} lang
 */
export function card(row, lang) {
  const st = statusOf(row);
  const printed = row.plain_name.toLowerCase() === row.name.toLowerCase() ? null : h('p', { class: 'printed' }, `On your report: ${row.name}`);
  return h('li', { class: 'card result', 'data-status': row.status, 'data-critical': String(row.critical), 'data-group': group(row) },
    h('div', { class: 'result-top' },
      h('div', {}, h('p', { class: 'cat' }, row.category), h('h3', {}, row.plain_name), printed),
      h('span', { class: `status ${st.kind}` }, h('span', { 'aria-hidden': 'true' }, st.mark), st.text)),
    h('p', { class: 'value' }, h('b', {}, row.value), h('span', {}, row.unit)),
    rangeBar(row),
    h('p', { class: 'range-line' }, row.range_text ? `Range printed on your report: ${row.range_text} ${row.unit}` : 'Your report did not print a range for this test.'),
    row.critical ? h('p', { class: 'crit-note' }, `Your lab marked this value "${row.flag}". Please contact your doctor promptly.`) : null,
    row.unit_note ? h('p', { class: 'unit-note', lang }, row.unit_note) : null,
    explanation(row, lang));
}

/**
 * @param {Analysed[]} rows
 * @param {string} lang
 */
export function renderCards(rows, lang) {
  const list = byId('cards');
  render(list, rows.map((row) => card(row, lang)));
  const counts = { all: rows.length, outside: 0, within: 0, no_range: 0 };
  for (const row of rows) counts[/** @type {'within'} */ (group(row))] += 1;
  const chips = FILTERS.filter(([key]) => key === 'all' || counts[/** @type {'all'} */ (key)] > 0).map(([key, label]) =>
    h('button', { type: 'button', class: 'chip', 'aria-pressed': String(key === 'all'), onclick: () => filter(key, label) },
      `${label} (${counts[/** @type {'all'} */ (key)]})`));
  render(byId('filters'), chips);
}

/**
 * @param {string} key
 * @param {string} label
 */
function filter(key, label) {
  let shown = 0;
  for (const li of byId('cards').querySelectorAll('li')) {
    const on = key === 'all' || /** @type {HTMLElement} */ (li).dataset.group === key;
    /** @type {HTMLElement} */ (li).hidden = !on;
    shown += Number(on);
  }
  for (const chip of byId('filters').querySelectorAll('button')) {
    chip.setAttribute('aria-pressed', String(chip.textContent?.startsWith(label)));
  }
  announce(`Showing ${shown} result${shown === 1 ? '' : 's'}: ${label.toLowerCase()}.`);
}
