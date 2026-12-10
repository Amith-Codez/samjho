// @ts-check
/** The summary table: every test on one screen, the ones to talk about first. Each name jumps to its card. */
import { byId, h, render } from '../dom.js';
import { statusOf } from '../format.js';

/** @typedef {import('../types.js').Result} Result */

const ORDER = { critical: 0, above: 1, below: 1, different: 1, no_range: 2, within: 3 };

/**
 * @param {Event} event
 * @param {number} index
 */
function jump(event, index) {
  event.preventDefault();
  const card = document.getElementById(`r-${index}`);
  if (!card) return;
  if (card.hidden) document.querySelector('#filters .chip')?.dispatchEvent(new MouseEvent('click'));
  card.scrollIntoView({ block: 'center' });
  card.focus({ preventScroll: true });
}

/** @param {Result} result */
export function renderTable(result) {
  const L = result.labels;
  const items = result.rows.map((row, i) => ({ row, i, st: statusOf(row, L) }))
    .sort((a, b) => ORDER[/** @type {'within'} */ (a.st.kind)] - ORDER[/** @type {'within'} */ (b.st.kind)]);
  const head = [L.ui_test, L.ui_result, L.ui_printed, L.ui_status].map((t) => h('th', { scope: 'col' }, t));
  const body = items.map(({ row, i, st }) => h('tr', { 'data-kind': st.kind },
    h('th', { scope: 'row' }, h('a', { href: `#r-${i}`, onclick: (/** @type {Event} */ e) => jump(e, i) }, row.plain_name)),
    h('td', { class: 'num' }, h('b', {}, row.value), ` ${row.unit}`),
    h('td', { class: 'num' }, row.range_text || '–'),
    h('td', {}, h('span', { class: `status ${st.kind}` }, h('span', { 'aria-hidden': 'true' }, st.mark), st.text))));
  render(byId('table'),
    h('h3', { id: 'table-title' }, L.ui_glance),
    h('div', { class: 'table-wrap', tabindex: '0', role: 'region', 'aria-labelledby': 'table-title' },
      h('table', { class: 'glance-table', lang: result.lang }, h('thead', {}, h('tr', {}, head)), h('tbody', {}, body))));
}
