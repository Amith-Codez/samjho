// @ts-check
/** Shared JSDoc types for API payloads. This module exports nothing at runtime. */

/**
 * @typedef {{name: string, value: string, unit: string, range_text: string, flag: string}} Row
 * @typedef {'within' | 'below' | 'above' | 'different' | 'no_range'} Status
 * @typedef {{what: string, why: string, source: string, source_url: string, ai_written: boolean}} Explanation
 * @typedef {{name: string, plain_name: string, category: string, value: string, number: number | null,
 *   unit: string, range_text: string, low: number | null, high: number | null, status: Status, flag: string,
 *   critical: boolean, unit_note: string, lab_note: string, explanation: Explanation}} Analysed
 * @typedef {{total: number, within: number, outside: number, no_range: number, sentence: string}} Summary
 * @typedef {{rules: number, sentences_checked: number, sentences_removed: number, passed: boolean}} Safety
 * @typedef {{rows: Analysed[], summary: Summary, questions: string[], terms: {term: string, meaning: string}[],
 *   safety: Safety, lang: string, provider: string, notes: string[], labels: Record<string, string>}} Result
 * @typedef {{rows: Row[], method: 'pdf-text' | 'text' | 'ai' | 'typed' | 'sample', provider: string, notes: string[], skipped?: string[]}} ReadResult
 * @typedef {{name: string, unit: string, before: string, after: string, delta: number | null,
 *   direction: 'up' | 'down' | 'same' | 'not_compared', status_before: Status, status_after: Status, note: string}} Change
 * @typedef {{earlier_on: string | null, later_on: string | null, changes: Change[], only_earlier: string[], only_later: string[]}} Comparison
 * @typedef {{rows: Row[], taken_on: string | null}} DatedReport
 */

export {};
