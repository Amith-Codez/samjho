// @ts-check
/** Words and marks for statuses, plus small formatting helpers. Colour is never the only signal. */

/** @typedef {import('./types.js').Analysed} Analysed */

const LABELS = {
  within: ['✓', 'Within range'],
  above: ['↑', 'Above range'],
  below: ['↓', 'Below range'],
  different: ['≠', 'Differs from range'],
  no_range: ['–', 'No range printed'],
};

/**
 * @param {Analysed} row
 * @returns {{mark: string, text: string, kind: string}}
 */
export function statusOf(row) {
  if (row.critical) return { mark: '!', text: 'Marked critical by the lab', kind: 'critical' };
  const [mark, text] = LABELS[row.status];
  return { mark, text, kind: row.status };
}

/**
 * Format a number for a chart label: at most 2 decimals, no trailing zeros.
 * @param {number} n
 */
export const short = (n) => String(Number(n.toFixed(2)));

/**
 * @param {number} count
 * @param {string} word
 */
export const plural = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;
