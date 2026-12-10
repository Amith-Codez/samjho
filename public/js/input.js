// @ts-check
/** Step 1: upload a file, paste text, type values, or load the sample report. */
import { byId } from './dom.js';
import { getJSON, postJSON } from './api.js';
import { state } from './state.js';

/** @typedef {import('./types.js').ReadResult} ReadResult */

const MAX_BYTES = 3 * 1024 * 1024;
const TYPES = new Set(['application/pdf', 'image/png', 'image/jpeg', 'image/webp']);

/**
 * @param {File} file
 * @returns {Promise<string>} base64 without the data: prefix
 */
function toBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',', 2)[1] ?? '');
    reader.onerror = () => reject(new Error('read'));
    reader.readAsDataURL(file);
  });
}

/**
 * Check a file in the browser first, so a wrong file never leaves the device.
 * @param {File} file
 * @returns {string} a problem to show, or ""
 */
export function fileProblem(file) {
  if (!TYPES.has(file.type)) return 'Please choose a PDF, JPG, PNG or WEBP file.';
  if (file.size > MAX_BYTES) return 'That file is over 3 MB. Try a smaller photo or a PDF.';
  return '';
}

/**
 * @param {File} file
 * @returns {Promise<ReadResult>}
 */
export async function readFile(file) {
  const data = await toBase64(file);
  const kind = file.type === 'application/pdf' ? 'pdf' : 'image';
  return postJSON('/api/read', { kind, mime: file.type, data });
}

/**
 * @param {string} text
 * @returns {Promise<ReadResult>}
 */
export function readText(text) {
  return postJSON('/api/read', { kind: 'text', mime: 'text/plain', data: text });
}

/** @returns {Promise<ReadResult>} the sample report, remembering its earlier report for comparison */
export async function readSample() {
  const sample = await getJSON('/api/sample');
  state.earlier = sample.earlier;
  state.takenOn = sample.latest.taken_on;
  byId('paste').dataset.sample = sample.text;
  return { rows: sample.latest.rows, method: 'sample', provider: 'Sample', notes: [] };
}

/** @returns {Promise<string>} sample report text for the paste box */
export async function sampleText() {
  const box = byId('paste');
  if (!box.dataset.sample) box.dataset.sample = (await getJSON('/api/sample')).text;
  return box.dataset.sample ?? '';
}

/**
 * Wire drag-and-drop on the drop zone to a handler.
 * @param {(file: File) => void} onFile
 */
export function initDrop(onFile) {
  const drop = byId('drop');
  const input = /** @type {HTMLInputElement} */ (byId('file'));
  /** @param {boolean} on */
  const over = (on) => { drop.dataset.over = String(on); };
  drop.addEventListener('dragover', (e) => { e.preventDefault(); over(true); });
  drop.addEventListener('dragleave', () => over(false));
  drop.addEventListener('drop', (e) => {
    e.preventDefault();
    over(false);
    const file = e.dataTransfer?.files[0];
    if (file) onFile(file);
  });
  input.addEventListener('change', () => {
    const file = input.files?.[0];
    input.value = '';
    if (file) onFile(file);
  });
}
