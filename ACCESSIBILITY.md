# Accessibility (WCAG 2.2 AA)

Verified by axe-core in Playwright on every push: **0 violations** in light, dark, Hindi, 360 px, and 320 px (400% zoom) with forced colours.

- **Never colour alone.** Every status has a symbol (✓ ↑ ↓ ≠ –) and words ("Below range"). Range bars are decorative (`aria-hidden`) because the range is also written out.
- **Keyboard.** Skip link; WAI-ARIA tabs with arrow keys, Home and End; visible 3 px focus rings; scrollable tables are focusable regions; after each step focus moves to the new heading.
- **Screen readers.** Landmarks and one `h1`; live announcements for "Read 14 tests", filters and errors; form errors use `role="alert"` and focus the first bad field with `aria-invalid`; every table cell input is labelled "Result, row 3"; translated text carries `lang="hi"`/`lang="te"` so voices pronounce it correctly.
- **Reading support.** Larger-text toggle (112.5%), Read aloud, plain words aimed at a 12-year-old reading level, and progressive disclosure (explanations open on demand).
- **Motion and contrast.** Respects `prefers-reduced-motion`; all text meets 4.5:1 in both themes; forced-colours mode keeps borders and focus visible.
- **Touch.** Buttons, chips and toggles are at least 44 px; no sideways scrolling down to 320 px.
