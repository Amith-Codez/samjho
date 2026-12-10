// @ts-check
/** Words and marks for statuses, plus small formatting helpers. Colour is never the only signal. */

/** @typedef {import('./types.js').Analysed} Analysed */

const MARKS = { within: '✓', above: '↑', below: '↓', different: '≠', no_range: '–', critical: '!' };
/** English labels; the server sends the same keys in the reader's language. */
export const EN_LABELS = {
  ui_within: 'Within range', ui_above: 'Above range', ui_below: 'Below range',
  ui_different: 'Differs from the reference', ui_no_range: 'Not compared', ui_critical: 'Marked critical by the lab',
};

/**
 * @param {Analysed} row
 * @param {Record<string, string>} [labels]
 * @returns {{mark: string, text: string, kind: string}}
 */
export function statusOf(row, labels = EN_LABELS) {
  const kind = row.critical ? 'critical' : row.status;
  const key = /** @type {keyof typeof EN_LABELS} */ (`ui_${kind}`);
  return { mark: MARKS[kind], text: labels[key] ?? EN_LABELS[key], kind };
}

/**
 * Format a number for a chart label: at most 2 decimals, Indian digit grouping.
 * @param {number} n
 */
export const short = (n) => n.toLocaleString('en-IN', { maximumFractionDigits: 2 });

/**
 * @param {number} count
 * @param {string} word
 */
export const plural = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;
