// @ts-check
/** The summary card: one calm sentence, three counts, a proportion bar and the safety receipt. */
import { byId, h, render, svg } from '../dom.js';
import { plural } from '../format.js';

/** @typedef {import('../types.js').Result} Result */

/** @param {Result['summary']} s */
function mix(s) {
  const parts = [['ok', s.within], ['watch', s.outside], ['none', s.no_range]];
  let at = 0;
  const rects = parts.filter(([, n]) => Number(n) > 0).map(([kind, n]) => {
    const width = (Number(n) / s.total) * 100;
    const rect = svg('rect', { x: at, y: 0, width, height: 10, class: `mix-${kind}` });
    at += width;
    return rect;
  });
  return svg('svg', { class: 'mixbar', viewBox: '0 0 100 10', preserveAspectRatio: 'none', 'aria-hidden': 'true' }, rects);
}

/**
 * @param {string} kind
 * @param {number} n
 * @param {string} label
 */
const count = (kind, n, label) => h('div', { class: `count ${kind}` }, h('b', {}, n), h('span', {}, label));

/**
 * @param {Result} result
 * @param {string | null} takenOn
 */
export function renderSummary(result, takenOn) {
  const s = result.summary;
  const safe = result.safety;
  const when = takenOn ? ` · sample taken ${new Date(takenOn).toLocaleDateString('en-IN', { dateStyle: 'medium' })}` : '';
  render(byId('summary'),
    h('div', {},
      h('p', { class: 'kicker' }, `${plural(s.total, 'test')} checked${when}`),
      h('h2', { id: 'summary-title', tabindex: '-1' }, 'Your report, ', h('span', { class: 'serif' }, 'in plain words')),
      h('p', { class: 'sentence', lang: result.lang }, s.sentence),
      h('p', { class: 'safety' },
        h('span', { class: 'badge' }, safe.passed ? '✓ Safety Guard passed' : 'Safety Guard'),
        `${safe.rules} rules · ${plural(safe.sentences_checked, 'AI sentence')} checked · ${safe.sentences_removed} removed`),
      result.notes.length ? h('div', { class: 'notes' }, result.notes.map((n) => h('p', {}, n))) : null),
    h('div', {},
      h('div', { class: 'counts' },
        count('ok', s.within, 'within range'),
        count('watch', s.outside, 'outside range'),
        count('none', s.no_range, 'no range printed')),
      mix(s)));
}
