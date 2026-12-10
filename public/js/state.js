// @ts-check
/** The page's only memory. Nothing here is written to storage: closing the tab forgets it. */

/** @typedef {import('./types.js').Result} Result */
/** @typedef {import('./types.js').DatedReport} DatedReport */

/**
 * @type {{method: string, provider: string, notes: string[], result: Result | null,
 *   lang: string, earlier: DatedReport | null, takenOn: string | null, questions: string[]}}
 */
export const state = { method: '', provider: '', notes: [], result: null, lang: 'en', earlier: null, takenOn: null, questions: [] };

/** Forget everything about the current report. */
export function clearState() {
  Object.assign(state, { method: '', provider: '', notes: [], result: null, earlier: null, takenOn: null, questions: [] });
}
