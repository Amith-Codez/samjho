# Design: "Clinical Calm"

People open a lab report worried. Every design choice tries to lower that worry without hiding anything.

## Colour psychology
- **Deep teal `#0B5F66`** for the brand: trustworthy and clinical without hospital coldness.
- **Warm paper `#F6F5F1`** background instead of stark white: feels like a letter, not a machine.
- **Green-teal `#0D7558`** for "within range" and **amber `#9A5205`** for "outside range". Amber says "worth a look", red says "danger"; most out-of-range values are not dangerous, so we don't use red for them.
- **Red `#B42318` only when the lab itself marks a value critical.** Then it's honest to be urgent.
- Full dark theme with the same meanings, every pair checked at 4.5:1 or better.

## Typography
Inter for reading, Inter Tight for headings, an Instrument Serif italic accent ("in plain words") for warmth, tabular numbers so values line up.

## Flow
1. **Add**: three ways in, plus a sample, so nobody is stuck.
2. **Check**: an editable table. Users trust what they've confirmed, and it catches OCR mistakes before they become explanations.
3. **Understand**: summary first (the answer), then filters (focus), then cards (detail on demand), then compare, questions and words.

## Words
- Never "normal", "healthy", "bad" or "abnormal": we say "within / outside the range printed on your report".
- Every outside value comes with "values outside a range are common and are not a diagnosis".
- Questions are phrased in the first person so users can read them aloud to their doctor.

## Components
Range bar (band + marker + bound labels), status pill (symbol + word), summary counts with a proportion bar, Safety Guard receipt, privacy panel with one clear destructive action.
