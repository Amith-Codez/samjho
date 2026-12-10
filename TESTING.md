# Testing

`make check` runs everything CI runs: lint, types, Python tests with a 95% branch-coverage gate, JS unit tests, then browser and accessibility tests.

| Suite | What it proves |
|---|---|
| `tests/test_ranges.py` | Every common range format; status for edge values (exactly on the bound, strict `<`, word results); a **Hypothesis property test** that the status always matches plain arithmetic. |
| `tests/test_textparse.py` | Report lines with flags before units, tabs, names with digits ("Vitamin B12", "T3") and word results; headers are never turned into tests. |
| `tests/test_real_world.py` | 11 real Indian report lines parsed exactly; 6 personal-detail lines (phone, bill, doctor, age, date) never become tests; broken PDF lines rejoined; tiered ranges shown as printed; the lab's own flag wins; urea and BUN kept apart; **frozen Hindi and Telugu catalogues complete, in the right script, with every placeholder intact and no word for "normal"**; strict request shapes; chunked bodies refused; forwarded IPs trusted only on Vercel; the rate limiter's memory stays bounded. |
| `tests/test_safety.py` | At least two forbidden sentences per rule; **27 sentences written by a hostile reviewer, every one removed**; neutral teaching text passes; every glossary sentence and template question passes the guard. |
| `tests/test_engine.py` | Glossary aliases, prefixes ("S.", "Serum"), brackets and typos; unknown tests aren't guessed; summaries never say "normal" and always mention a doctor; critical questions come first; comparisons refuse different units. |
| `tests/test_files_and_ai.py` | Magic-byte and size checks; a real PDF built in memory is read **without calling AI**; photos go to AI and bad rows are dropped; AI down or offline gives friendly messages; report text is escaped inside the prompt; AI explanations are guarded, cached and re-checked; Hindi and Telugu never call AI. |
| `tests/test_llm_chain.py` | Gemini to Groq fail-over, circuit breaker, one connection pool per event loop, files only go to providers that can read them, keys never exposed. |
| `tests/test_api.py` | Every endpoint, validation errors, body limits, rate limits, spoofed headers, security headers, static files, API docs disabled. |
| `tests/js/format.test.js` | Every status has a symbol and words (never colour alone); critical outranks the range status; range-bar scale always contains the band and the value; labels follow the reader's language. |
| `tests/e2e/app.spec.js` | Real Chromium with **no AI keys**: sample flow, typed values with a focused error, paste and edit, unreadable lines added by hand, sample history never leaks, Hindi, keyboard tabs, delete everything, larger text and dark theme, and **axe WCAG 2.2 AA with 0 violations in light, dark, Hindi, 360 px and 320 px with forced colours**, with no sideways scrolling. |

## Results
| Gate | Result |
|---|---|
| pytest + Hypothesis | 188 passed, 98.3% branch coverage |
| Playwright + axe-core | 12 passed, 0 violations |
| node:test | 6 passed |
| mypy `--strict`, tsc `checkJs` | clean |
| ruff, ESLint | clean |
| pip-audit, npm audit | 0 known vulnerabilities |

All AI calls in tests go through a scripted fake (`tests/fakes.py`), so the suite is fast, offline and deterministic.
