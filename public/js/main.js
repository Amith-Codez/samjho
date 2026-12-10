// @ts-check
/** Wires the page: the three steps, the actions, privacy controls and the status pill. */
import { byId, h, render, announce } from './dom.js';
import { getJSON, postJSON, ApiError } from './api.js';
import { initTheme } from './theme.js';
import { initTabs } from './tabs.js';
import { toast } from './toast.js';
import { show } from './steps.js';
import { state, clearState } from './state.js';
import { fillReview, addRow, readReview } from './review.js';
import { fileProblem, readFile, readText, readSample, sampleText, initDrop } from './input.js';
import { stopSpeaking } from './speech.js';
import { renderSummary } from './result/summary.js';
import { renderCards } from './result/cards.js';
import { renderTable } from './result/table.js';
import { renderQuestions, renderTerms } from './result/questions.js';
import { renderCompare } from './result/compare.js';
import { renderActions } from './result/actions.js';
import { initSize } from './size.js';
import { renderAbout } from './about.js';
import { startBusy } from './busy.js';

/** @typedef {import('./types.js').ReadResult} ReadResult */

const READ_STEPS = ['Checking your file…', 'Reading each result…', 'Lining up the ranges…', 'Almost there…'];

/**
 * Run a read step with a busy state and friendly errors, then go to step 2.
 * @param {() => Promise<ReadResult>} job
 * @param {HTMLElement} busyEl
 */
async function reading(job, busyEl) {
  const error = byId('add-error');
  error.textContent = '';
  const stop = startBusy(READ_STEPS);
  busyEl.dataset.busy = 'true';
  busyEl.setAttribute('aria-busy', 'true');
  state.earlier = null; // a new report never inherits the sample's history (the sample sets its own)
  state.takenOn = null;
  try {
    const result = await job();
    fillReview(result.rows, result.method, result.notes, result.skipped);
    show('check');
    announce(`Read ${result.rows.length} tests. Please check them.`);
  } catch (err) {
    error.textContent = err instanceof ApiError ? err.message : 'Something went wrong. Please try again.';
  } finally {
    stop();
    busyEl.dataset.busy = 'false';
    busyEl.removeAttribute('aria-busy');
  }
}

/** @param {File} file */
function onFile(file) {
  const problem = fileProblem(file);
  if (problem) { byId('add-error').textContent = problem; return; }
  void reading(() => readFile(file), byId('drop'));
}

/** @param {boolean} on */
function explaining(on) {
  const button = /** @type {HTMLButtonElement} */ (byId('explain'));
  button.disabled = on;
  render(byId('explain-text'), on ? 'Explaining…' : 'Explain my report');
  if (on) button.prepend(h('span', { class: 'spinner', 'aria-hidden': 'true' }));
  else button.querySelector('.spinner')?.remove();
}

async function explain() {
  const { rows, invalid, message } = readReview();
  const error = byId('check-error');
  if (invalid) { error.textContent = message; invalid.focus(); return; }
  if (!rows.length) { error.textContent = 'Add at least one test.'; return; }
  const lang = /** @type {HTMLSelectElement} */ (byId('lang')).value;
  explaining(true);
  try {
    showResult(await postJSON('/api/explain', { rows, lang }), rows);
  } catch (err) {
    error.textContent = err instanceof ApiError ? err.message : 'Something went wrong. Please try again.';
  } finally {
    explaining(false);
  }
}

/**
 * @param {import('./types.js').Result} result
 * @param {import('./types.js').Row[]} rows
 */
function showResult(result, rows) {
  renderSummary(result, state.takenOn);
  renderTable(result);
  renderCards(result.rows, result.labels, result.lang);
  renderQuestions(result.questions, result.lang);
  renderTerms(result.terms);
  renderCompare(rows);
  renderActions(result, () => { stopSpeaking(); show('check'); });
  show('understand');
  announce(`Explained ${result.rows.length} tests. ${result.summary.sentence}`);
}

function deleteEverything() {
  stopSpeaking();
  clearState();
  for (const id of ['rows', 'skipped', 'summary', 'table', 'cards', 'filters', 'questions', 'terms', 'compare', 'actions']) render(byId(id));
  /** @type {HTMLTextAreaElement} */ (byId('paste')).value = '';
  byId('compare').hidden = true;
  show('add');
  toast('Everything on this page has been deleted. Nothing was ever saved on our side.');
}

async function status() {
  try {
    const [health, about] = await Promise.all([getJSON('/api/health'), getJSON('/api/about')]);
    byId('mode').textContent = health.ai ? 'AI ready' : 'Code-only mode';
    byId('mode-dot').dataset.on = String(health.ai);
    renderAbout(about);
  } catch {
    byId('mode').textContent = 'Offline';
  }
}

function wireHero() {
  byId('hero-sample').addEventListener('click', () => reading(readSample, byId('hero-sample')));
  byId('hero-add').addEventListener('click', (e) => { e.preventDefault(); show('add'); });
}

function wire() {
  wireHero();
  initTheme();
  initSize();
  initTabs(byId('tab-upload').parentElement ?? document.body);
  initDrop(onFile);
  const paste = /** @type {HTMLTextAreaElement} */ (byId('paste'));
  byId('read-text').addEventListener('click', () => {
    if (!paste.value.trim()) { byId('add-error').textContent = 'Paste your report text first.'; paste.focus(); return; }
    void reading(() => readText(paste.value), byId('read-text'));
  });
  byId('paste-sample').addEventListener('click', async () => { paste.value = await sampleText(); paste.focus(); });
  byId('start-typing').addEventListener('click', () => { clearState(); fillReview([], 'typed'); addRow(); addRow(); show('check', { focus: false }); byId('rows').querySelector('input')?.focus(); });
  byId('sample').addEventListener('click', () => reading(readSample, byId('sample')));
  byId('add-row').addEventListener('click', () => addRow());
  byId('back').addEventListener('click', () => show('add'));
  byId('explain').addEventListener('click', explain);
  byId('delete-all').addEventListener('click', deleteEverything);
  addEventListener('beforeprint', () => { for (const d of document.querySelectorAll('details')) d.open = true; });
  void status();
}

wire();
