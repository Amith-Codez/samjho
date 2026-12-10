// @ts-check
/** WAI-ARIA tabs: click, arrow keys, Home and End. */

/** @param {HTMLElement} list */
export function initTabs(list) {
  const tabs = /** @type {HTMLElement[]} */ ([...list.querySelectorAll('[role="tab"]')]);
  /** @param {HTMLElement} tab */
  const select = (tab) => {
    for (const t of tabs) {
      const on = t === tab;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      const panel = document.getElementById(t.getAttribute('aria-controls') ?? '');
      if (panel) panel.hidden = !on;
    }
    tab.focus();
  };
  const keys = { ArrowRight: 1, ArrowLeft: -1 };
  list.addEventListener('keydown', (e) => {
    const at = tabs.indexOf(/** @type {HTMLElement} */ (document.activeElement));
    if (at < 0) return;
    const step = keys[/** @type {'ArrowRight'} */ (e.key)];
    const next = step ? (at + step + tabs.length) % tabs.length : e.key === 'Home' ? 0 : e.key === 'End' ? tabs.length - 1 : -1;
    if (next < 0) return;
    e.preventDefault();
    select(tabs[next]);
  });
  for (const tab of tabs) tab.addEventListener('click', () => select(tab));
}
