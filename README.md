# Samjho: understand your lab report in plain language

[![CI](https://github.com/Amith-Codez/samjho/actions/workflows/ci.yml/badge.svg)](https://github.com/Amith-Codez/samjho/actions/workflows/ci.yml) [![CodeQL](https://github.com/Amith-Codez/samjho/actions/workflows/codeql.yml/badge.svg)](https://github.com/Amith-Codez/samjho/actions/workflows/codeql.yml) ![Coverage 98%](https://img.shields.io/badge/coverage-98%25_branch-brightgreen) ![WCAG 2.2 AA](https://img.shields.io/badge/WCAG_2.2_AA-0_violations-brightgreen) ![Safety Guard](https://img.shields.io/badge/Safety_Guard-9_rules-0B5F66) [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

> **AI explains. Code decides.**
> *Samjho* (समझो, Hindi): "understand".

A lab report is a page of numbers, units and abbreviations, and the person it belongs to usually reads it alone, anxious, days before seeing a doctor. Samjho turns it into plain language **without ever diagnosing**.

Upload a PDF or photo, paste the text, or type the values. You **check every value** we read. Then **code** compares each result with the range **printed on your own report** (never a generic "normal"), a **reviewed glossary** explains 49 common tests, AI explains only the rest, and a **Safety Guard** removes any AI sentence that diagnoses, prescribes, recommends treatment, dismisses a result or alarms. You leave with a **summary table**, neutral **questions for your doctor**, and the same page in **Hindi or Telugu**, written as fixed, tested text rather than live machine translation.

**Live app:** https://samjho-report-smoky.vercel.app · **Stack:** Python 3.12, FastAPI, Pydantic v2, pypdf, Gemini (google-genai, reads photos) with Groq as text backup, vanilla JS modules, Vercel

| Your results, explained calmly | The same report in Hindi | Phone, dark mode |
|---|---|---|
| ![Summary card with what to do next, then the summary table with outside-range results first](docs/result.png) | ![The result in Hindi: summary, counts, next steps and table labels, all fixed and tested text](docs/hindi.png) | ![The same result on a 390 px phone in dark mode](docs/mobile-dark.png) |

---

**Contents:** [Chosen vertical](#chosen-vertical) · [The brief, clause by clause](#the-brief-clause-by-clause) · [How it works](#how-it-works) · [Approach and logic](#approach-and-logic) · [Assumptions](#assumptions) · [Verification](#verification-reproduce-with-make-check) · [Evaluation map](#evaluation-map) · [Run it](#run-it)

## Chosen vertical

**Medical report explainer.** Medical reports are full of abbreviations, technical terms, units and reference ranges that patients find hard to read. Many people leave appointments unsure what a result means or what to ask their doctor.

**Persona:** an adult in India holding their own (or a parent's) lab report, a PDF on WhatsApp or a printed page, before the doctor's appointment. They are often more at home in Hindi or Telugu than in English. **The context Samjho decides from:** the range printed on *that* report, the lab's own H/L and critical flags, the units, the reader's language, and an earlier report if one is given. Full mapping: [PROBLEM_ALIGNMENT.md](PROBLEM_ALIGNMENT.md).

## The brief, clause by clause

| The challenge asks for | Where Samjho does it |
|---|---|
| Upload a PDF or image | Drop zone: text PDFs are read **by code** (`pypdf` + a line parser, no AI). Photos and scans are read by Gemini vision, which copies rows only. Type and size are checked in the browser; type, size and magic bytes again on the server. |
| ...or enter test names, values, units and ranges | "Type values" tab and the editable **Check what we read** table. Paste-text also works. Lines the parser can't read are **listed, never silently dropped**, with "Add as a test". Lines with personal details (name, phone, doctor, bill) are dropped before anything else sees them. A result that should be a number but isn't is flagged before explaining. |
| Plain-language explanations of terms and what each test measures | Each card shows what the test measures (no tap needed) and, one tap away, why it's ordered, from a **49-test glossary adapted from MedlinePlus (NIH)**, linked to the source. Unknown tests get an AI explanation labelled *AI-written · safety-checked*. "Words on your report" decodes units and flags (g/dL, µIU/mL, H, L...). |
| Readable summary table, inside vs outside the **range supplied by the report** | `app/core/ranges.py` parses "12.0 - 15.5", "< 200", "Up to 5.7", "> 40" and word results, and decides **Within, Above, Below, Differs or Not compared**, with symbol + word + colour (never colour alone). It never substitutes its own range, and **the lab's own H/L flag always wins** at a boundary. A **summary table** (Test · Your result · Range printed · Status) lists outside-range results first; each name jumps to its card. Tiered ranges ("Desirable < 200, Borderline 200-239") are shown as printed, never guessed. |
| Neutral questions for the doctor | Generated **by code** from the results (critical-flagged first), tickable, plus your own; included when you copy or print. |
| Privacy controls: explain data handling, offer delete | Privacy panel says exactly what happens; nothing is stored or logged server-side; **Delete everything now** wipes the page. |
| MVP: extract name, result, unit, range | `ReportRow` (strict Pydantic) from every input path. |
| MVP: explanation per test + summary | Every card + a neutral summary sentence that always points to a doctor. |
| MVP: clear medical disclaimer | Always visible on the result, in the footer, the print-out and the copied text. |
| Optional: multiple languages + text-to-speech | Hindi and Telugu: summary, questions, 49 explanations and every result label come from **fixed catalogues** (`app/data/i18n/`), translated once at build time and checked by tests (placeholders intact, script correct, no word for "normal" or "healthy"). No model ever sees your numbers to translate them. **Read aloud** with the browser's own voices (`hi-IN`, `te-IN`, `en-IN`). |
| Optional: compare two reports | Matched **by test and unit only**; different units are never compared; changes described as "went up/down", never better/worse. The sample includes an earlier report. |
| Optional: export to share | Print or save as PDF (print stylesheet), Copy summary, native Share. |
| **SAFETY**: must not diagnose, prescribe, recommend treatment or tell a user to ignore a result | The **Safety Guard** (`app/core/safety.py`): 9 sentence rules + 1 result rule, run on every AI sentence. It never names a condition, never says what a high or low value means, and names no medicine, food, supplement or remedy. It never dismisses or alarms, never predicts, and refuses any sentence its rules can't read. Violating sentences are removed and counted, and the count is shown to the user. **27 sentences written by a hostile reviewer are in the test suite; every one is removed.** Test names are vetted before reaching the AI, so an instruction hidden in a "test name" is never sent. If the lab itself flags a value critical, Samjho quotes it and says "contact your doctor promptly". |

## How it works

```mermaid
flowchart LR
  A["PDF, photo, pasted text<br/>or typed values"] --> B{"Has a text layer?"}
  B -- "yes" --> C["Code parser<br/>textparse.py"]
  B -- "photo or scan" --> D["Gemini vision<br/>copies rows only"]
  C --> E["You check and edit<br/>every value"]
  D --> E
  E --> F["Range engine, ranges.py<br/>arithmetic on the printed range"]
  F --> G["Glossary: 49 tests<br/>fixed English, Hindi, Telugu"]
  F --> H["Unknown test names, vetted<br/>AI explains by name only"]
  H --> I["Safety Guard<br/>9 rules, removes and counts"]
  G --> J["Summary, table, cards,<br/>questions for your doctor"]
  I --> J
```

## Approach and logic

- **Decisions follow the report's own context.** The status comes from the range printed on this report. A lab's H/L flag beats a boundary value. A lab-marked critical value switches the advice to "contact your doctor promptly". Two reports are compared only when the test and the unit match. The reader's language picks a fixed catalogue.
- **Code decides every status.** An LLM must never be the thing that says "your sugar is high". Statuses come from arithmetic on the report's own range, tested with Hypothesis property tests.
- **AI is kept on a short leash.** At runtime it does exactly two jobs: copy rows from a photo (or text our code can't read), and explain tests the glossary doesn't know, from their names alone. Every answer is schema-validated, and every sentence passes the Safety Guard. Translation happened once, at build time, into files a person can review.
- **Works with no AI at all.** With no keys, typed, pasted and text-PDF reports still get statuses, explanations, questions and comparisons ("Code-only mode"). The browser tests run this way.
- **Calm by design.** Outside-range values are amber, not red; red is reserved for values the lab itself marks critical. We never say "normal" or "healthy", only "within the range printed on your report".

## Assumptions

- Reports follow the common layout: one test per line with value, unit and printed range. Lines that don't fit are listed so the user can add them by hand, never silently dropped.
- The range printed on the report is the right one for this person, since labs print age- and sex-specific ranges. Samjho never substitutes its own.
- Text PDFs, pasted text and typed values need no AI. Photos and scans need a Gemini key; with no keys Samjho runs in code-only mode.
- One report, one request, in memory: nothing is stored.
- Samjho is educational, not a medical device. A doctor interprets the results.

## Verification (reproduce with `make check`)

| Gate | Result |
|---|---|
| Python tests (pytest + Hypothesis) | **188 passed**, **98.3% branch coverage** (gate 95%), including 27 hostile sentences, 18 real Indian report lines and 6 personal-detail lines |
| Browser tests (Playwright + axe-core WCAG 2.2 AA) | **12 passed, 0 violations**: light, dark, Hindi, 360 px phone, 320 px + forced colours |
| JS unit tests (node:test) | 6 passed |
| Types | mypy `--strict` clean; tsc `checkJs` strict clean |
| Lint | ruff (incl. security `S`, complexity ≤ 8), ESLint (≤ 200 lines/file, ≤ 30 lines/function, complexity ≤ 8, no `innerHTML`) |
| Supply chain | pip-audit and npm audit: 0 known vulnerabilities; CodeQL on every push; pinned versions |

## Evaluation map

| Criterion | Read | Key files |
|---|---|---|
| Problem alignment | [PROBLEM_ALIGNMENT.md](PROBLEM_ALIGNMENT.md), [the brief, clause by clause](#the-brief-clause-by-clause) | `app/core/ranges.py`, `app/core/questions.py`, `app/data/glossary.json` |
| Security | [SECURITY.md](SECURITY.md), [PROMPTS.md](PROMPTS.md) | `app/core/safety.py`, `app/security/middleware.py`, `app/core/files.py`, `app/models.py` |
| Code quality | [CODE_QUALITY.md](CODE_QUALITY.md), [DESIGN.md](DESIGN.md) | `pyproject.toml`, `eslint.config.js`, `app/core/service.py`, `app/llm/client.py` |
| Testing | [TESTING.md](TESTING.md) | `tests/`, `tests/e2e/app.spec.js`, `.github/workflows/ci.yml` |
| Accessibility | [ACCESSIBILITY.md](ACCESSIBILITY.md) | `public/index.html`, `public/css/tokens.css`, `public/js/tabs.js`, `public/js/speech.js` |
| Efficiency | [EFFICIENCY.md](EFFICIENCY.md) | `app/core/service.py` (LRU cache, `asyncio.to_thread`), `app/llm/client.py` (circuit breaker), `vercel.json` |

## Run it

```bash
make install        # venv + npm + Playwright browser
make run            # http://localhost:8000 (keys optional, see .env.example)
make check          # lint, types, tests, browser + accessibility tests
```

## Project map

```
app/core/ranges.py     range parser and status engine (the "code decides" part)
app/core/safety.py     Safety Guard rules
app/core/textparse.py  report text -> rows, no AI; unreadable lines returned, personal lines dropped
app/core/i18n.py       every sentence Samjho writes itself, in English, Hindi and Telugu
app/core/files.py      upload checks (MIME + magic bytes + size) and local PDF text
app/core/ai.py         the only place AI is called; prompts live in prompts/
app/core/service.py    read and explain journeys
app/data/glossary.json 49 reviewed tests + unit/term decoder
app/data/i18n/         frozen Hindi and Telugu text (scripts/translate.py, checked by tests)
public/                the app (vanilla ES modules, CSP-safe DOM helpers)
```

More detail: [PROBLEM_ALIGNMENT](PROBLEM_ALIGNMENT.md) · [SECURITY](SECURITY.md) · [TESTING](TESTING.md) · [ACCESSIBILITY](ACCESSIBILITY.md) · [DESIGN](DESIGN.md) · [CODE_QUALITY](CODE_QUALITY.md) · [EFFICIENCY](EFFICIENCY.md) · [PROMPTS](PROMPTS.md)

*Samjho is an educational tool, not a medical device. It does not diagnose, prescribe or recommend treatment.*
