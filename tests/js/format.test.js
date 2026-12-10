// @ts-check
// Pure browser helpers, tested in Node with no DOM.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { statusOf, short, plural, EN_LABELS } from '../../public/js/format.js';
import { scale } from '../../public/js/result/rangebar.js';

/** @param {Partial<import('../../public/js/types.js').Analysed>} over */
const row = (over) => /** @type {import('../../public/js/types.js').Analysed} */ ({ status: 'within', critical: false, ...over });

test('every status has a symbol and words, never colour alone', () => {
  for (const status of /** @type {const} */ (['within', 'above', 'below', 'different', 'no_range'])) {
    const s = statusOf(row({ status }));
    assert.ok(s.mark && s.text.length > 5, status);
    assert.equal(s.kind, status);
  }
});

test('a lab-marked critical value outranks the range status', () => {
  assert.deepEqual(statusOf(row({ status: 'above', critical: true })).kind, 'critical');
});

test('number and plural formatting', () => {
  assert.equal(short(12), '12');
  assert.equal(short(0.40000001), '0.4');
  assert.equal(short(1.256), '1.26');
  assert.equal(short(11000), '11,000');
  assert.equal(short(150000), '1,50,000');
  assert.equal(plural(1, 'test'), '1 test');
  assert.equal(plural(14, 'test'), '14 tests');
});

test('range-bar scale always contains the band and the value', () => {
  const cases = [[11.2, 12, 15.5], [186, null, 200], [52, 40, null], [400, null, 200], [0.1, 0.4, 4]];
  for (const [value, low, high] of cases) {
    const [min, max] = scale(/** @type {number} */ (value), low, high);
    assert.ok(min <= /** @type {number} */ (value) && /** @type {number} */ (value) <= max, `value ${value}`);
    if (low !== null) assert.ok(min <= low);
    if (high !== null) assert.ok(high <= max);
    assert.ok(min >= 0, 'no negative axis for positive values');
  }
});

test('status words follow the reader language and fall back to English', () => {
  const row = /** @type {any} */ ({ status: 'below', critical: false });
  assert.deepEqual(statusOf(row, { ui_below: 'दायरे से नीचे' }), { mark: '↓', text: 'दायरे से नीचे', kind: 'below' });
  assert.equal(statusOf(row, {}).text, 'Below range');
  assert.equal(statusOf({ ...row, critical: true }, {}).kind, 'critical');
});

test('every status kind has its own mark', () => {
  const kinds = ['within', 'above', 'below', 'different', 'no_range'];
  const marks = kinds.map((status) => statusOf(/** @type {any} */ ({ status, critical: false })).mark);
  assert.equal(new Set(marks).size, kinds.length);
  assert.ok(Object.values(EN_LABELS).every((t) => t.length > 0));
});
