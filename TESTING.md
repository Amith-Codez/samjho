# Testing

`make check` runs everything CI runs.

| Suite | What it proves |
|---|---|
| `tests/test_ranges.py` | Every common range format; status for edge values (exactly on the bound, strict `<`, word results); a **Hypothesis property test** that the status always matches plain arithmetic. |
| `tests/test_textparse.py` | Real report lines (flags before units, tabs, names with digits like "Vitamin B12" and "T3", word results); headers are never turned into tests. |
| `tests/test_safety.py` | A matrix of forbidden sentences, at least two per rule; neutral teaching text passes; **every glossary sentence and every template question passes the guard**. |
| `tests/test_engine.py` | Glossary aliases, prefixes ("S.", "Serum"), brackets and typos; unknown tests aren't guessed; summaries never say "normal" or "healthy" and always mention a doctor; critical questions come first; comparisons refuse different units. |
| `tests/test_files_and_ai.py` | Magic-byte and size checks; a real PDF built in memory is read **without calling AI**; photos go to AI and bad rows are dropped; AI down or offline gives friendly messages; AI explanations are guarded, cached and re-checked; translation falls back to English when it doesn't line up. |
| `tests/test_llm_chain.py` | Gemini → Groq fail-over, circuit breaker, files only go to providers that can read them, keys never exposed. |
| `tests/test_api.py` | Every endpoint, validation errors, body limits, rate limits, spoofed headers, security headers, static files. |
| `tests/js/` | Status words and symbols for every status; range-bar scale always contains the band and value. |
| `tests/e2e/` | Real Chromium, **no AI keys**: sample flow, typed values with a focused error, paste and edit, keyboard tabs, delete everything, larger text and dark theme, **axe WCAG 2.2 AA in light, dark, 360 px and 320 px with forced colours**, no sideways scrolling. |

All AI calls in tests use a scripted fake (`tests/fakes.py`), so tests are fast, offline and deterministic.
