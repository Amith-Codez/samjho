// @ts-check
/** The three-step flow: show one stage, mark progress, move focus to the new heading. */
import { byId } from './dom.js';

const ORDER = ['add', 'check', 'understand'];
const HEADINGS = { add: 'add-title', check: 'check-title', understand: 'results-title' };

/**
 * @param {'add' | 'check' | 'understand'} stage
 * @param {{focus?: boolean}} [opts]
 */
export function show(stage, opts = { focus: true }) {
  const at = ORDER.indexOf(stage);
  document.body.dataset.stage = stage;
  for (const el of document.querySelectorAll('[data-stage]')) {
    if (el instanceof HTMLElement) el.hidden = el.dataset.stage !== stage;
  }
  for (const li of byId('steps').querySelectorAll('li')) {
    const index = ORDER.indexOf(li.dataset.step ?? '');
    if (index === at) li.setAttribute('aria-current', 'step');
    else li.removeAttribute('aria-current');
    li.dataset.done = String(index < at);
  }
  if (opts.focus) focusHeading(stage);
}

/** @param {'add' | 'check' | 'understand'} stage */
function focusHeading(stage) {
  const heading = byId(stage === 'understand' ? 'summary-title' : HEADINGS[stage]);
  // Scroll the stage's top into view (below the floating header) so the disclaimer is seen first.
  (heading.closest('[data-stage]') ?? heading).scrollIntoView({ block: 'start' });
  heading.focus({ preventScroll: true });
}
