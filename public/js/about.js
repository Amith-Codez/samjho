// @ts-check
/** The How it works section: Safety Guard rules and a live run of the real guard on example sentences. */
import { byId, h, render } from './dom.js';

/**
 * @typedef {{id: string, label: string}} Rule
 * @typedef {{sentence: string, broken: string[]}} DemoLine
 */

/**
 * @param {DemoLine} line
 * @param {Map<string, string>} labels
 */
function demoLine(line, labels) {
  const kept = line.broken.length === 0;
  const why = line.broken.map((id) => labels.get(id) ?? id).join('; ');
  return h('li', { class: `line ${kept ? 'kept' : 'removed'}` },
    h('span', { class: 'said' }, `“${line.sentence}”`),
    h('span', { class: 'verdict' }, kept ? '✓ Shown' : `✕ Removed: ${why}`));
}

/** @param {{safety_rules: Rule[], demo: DemoLine[]}} about */
export function renderAbout(about) {
  const labels = new Map(about.safety_rules.map((r) => [r.id, r.label]));
  render(byId('guard-rules'), about.safety_rules.map((r) => h('li', {}, r.label)));
  render(byId('guard-demo'), about.demo.map((line) => demoLine(line, labels)));
  const removed = about.demo.filter((line) => line.broken.length).length;
  byId('guard-foot').textContent = `${removed} of ${about.demo.length} sentences removed · checked just now by app/core/safety.py`;
}
