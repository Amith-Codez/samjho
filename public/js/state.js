// @ts-check
/** The page's only memory. Nothing here is written to storage: closing the tab forgets it. */

/** @typedef {import('./types.js').DatedReport} DatedReport */

/** @type {{earlier: DatedReport | null, takenOn: string | null, questions: string[]}} */
export const state = { earlier: null, takenOn: null, questions: [] };

/** Forget everything about the current report. */
export function clearState() {
  Object.assign(state, { earlier: null, takenOn: null, questions: [] });
}
