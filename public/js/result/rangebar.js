// @ts-check
/** A small SVG scale: the report's range as a band, the result as a marker. Decorative; text says the same. */
import { svg } from '../dom.js';
import { short } from '../format.js';

/** @typedef {import('../types.js').Analysed} Analysed */

const W = 300;
const PAD = 10;

/**
 * Pick a scale wide enough to show the band and the value with room around them.
 * @param {number} value
 * @param {number | null} low
 * @param {number | null} high
 * @returns {[number, number]}
 */
export function scale(value, low, high) {
  const lo = low ?? 0;
  const hi = high ?? Math.max(lo * 2, value * 1.2, lo + 1);
  const span = Math.max(hi - lo, Math.abs(hi) * 0.1, 1e-6);
  const min = Math.min(low === null ? 0 : lo - span * 0.5, value - span * 0.15);
  const max = Math.max(hi + span * (high === null ? 0 : 0.5), value + span * 0.15);
  // Lab values are rarely negative: don't draw below zero unless the value itself is.
  return [value >= 0 ? Math.max(min, 0) : min, max];
}

/**
 * @param {Analysed} row
 * @returns {SVGElement | null}
 */
export function rangeBar(row) {
  if (row.number === null || (row.low === null && row.high === null)) return null;
  const [min, max] = scale(row.number, row.low, row.high);
  /** @param {number} n */
  const x = (n) => PAD + ((Math.min(Math.max(n, min), max) - min) / (max - min || 1)) * (W - PAD * 2);
  const bandFrom = x(row.low ?? min);
  const bandTo = x(row.high ?? max);
  const ticks = [row.low, row.high].filter((n) => n !== null).map((n) => /** @type {number} */ (n));
  return svg('svg', { class: 'bar', viewBox: `0 0 ${W} 44`, 'aria-hidden': 'true', focusable: 'false' },
    svg('rect', { class: 'track', x: PAD, y: 12, width: W - PAD * 2, height: 8, rx: 4 }),
    svg('rect', { class: 'band', x: bandFrom, y: 12, width: Math.max(bandTo - bandFrom, 2), height: 8, rx: 4 }),
    ticks.flatMap((n) => [
      svg('line', { class: 'tick', x1: x(n), x2: x(n), y1: 8, y2: 24 }),
      svg('text', { x: x(n), y: 40, 'text-anchor': 'middle' }, short(n)),
    ]),
    svg('circle', { class: 'marker', cx: x(row.number), cy: 16, r: 7 }));
}
