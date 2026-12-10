// @ts-check
/** Tiny safe DOM helpers. Text is always set as text, never parsed as HTML. */

/**
 * @typedef {string | number | Node | null | undefined | false} Child
 * @typedef {Record<string, string | number | boolean | EventListener | undefined>} Attrs
 */

const SVG_NS = 'http://www.w3.org/2000/svg';
const BANNED = new Set(['style', 'srcdoc', 'innerhtml']);

/**
 * Create an HTML element with attributes, listeners (keys starting "on") and children.
 * @param {string} tag
 * @param {Attrs} [attrs]
 * @param {...(Child | Child[])} children
 * @returns {HTMLElement}
 */
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) setAttr(el, key, value);
  append(el, children.flat());
  return el;
}

/**
 * Create an SVG element. Geometry is set as attributes, never as inline style.
 * @param {string} tag
 * @param {Attrs} [attrs]
 * @param {...(Child | Child[])} children
 * @returns {SVGElement}
 */
export function svg(tag, attrs = {}, ...children) {
  const el = /** @type {SVGElement} */ (document.createElementNS(SVG_NS, tag));
  for (const [key, value] of Object.entries(attrs)) setAttr(el, key, value);
  append(el, children.flat());
  return el;
}

/**
 * Set one attribute or listener; undefined and false mean "leave it off".
 * Inline styles, srcdoc and string event handlers are refused outright.
 * @param {Element} el
 * @param {string} key
 * @param {Attrs[string]} value
 */
function setAttr(el, key, value) {
  if (value === undefined || value === false) return;
  const name = key.toLowerCase();
  if (BANNED.has(name)) throw new Error(`Refusing unsafe attribute "${key}"`);
  if (typeof value === 'function') return el.addEventListener(name.slice(2), value);
  if (name.startsWith('on')) throw new Error(`Refusing string handler "${key}"`);
  el.setAttribute(key, value === true ? '' : String(value));
}

/**
 * Append children, turning strings and numbers into text nodes.
 * @param {Element} el
 * @param {Child[]} children
 */
export function append(el, children) {
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    el.append(typeof child === 'object' ? child : document.createTextNode(String(child)));
  }
}

/**
 * Replace everything inside an element.
 * @param {Element} el
 * @param {...(Child | Child[])} children
 */
export function render(el, ...children) {
  el.replaceChildren();
  append(el, children.flat());
}

/**
 * Get a required element by id.
 * @template {HTMLElement} T
 * @param {string} id
 * @returns {T}
 */
export function byId(id) {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Missing #${id}`);
  return /** @type {T} */ (el);
}

/**
 * Say something to screen-reader users without moving focus.
 * @param {string} message
 */
export function announce(message) {
  const live = byId('announcer');
  live.textContent = '';
  window.setTimeout(() => { live.textContent = message; }, 50);
}

/** @returns {boolean} true when motion should be minimal (reduced motion or a hidden tab). */
export const calm = () => document.hidden || window.matchMedia('(prefers-reduced-motion: reduce)').matches;
