# Samjho: understand your lab report in plain language

[![CI](https://github.com/Amith-Codez/samjho/actions/workflows/ci.yml/badge.svg)](https://github.com/Amith-Codez/samjho/actions/workflows/ci.yml) [![CodeQL](https://github.com/Amith-Codez/samjho/actions/workflows/codeql.yml/badge.svg)](https://github.com/Amith-Codez/samjho/actions/workflows/codeql.yml) ![Coverage 98%](https://img.shields.io/badge/coverage-98%25_branch-brightgreen) ![WCAG 2.2 AA](https://img.shields.io/badge/WCAG_2.2_AA-0_violations-brightgreen) ![Safety Guard](https://img.shields.io/badge/Safety_Guard-8_rules-0B5F66) [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

> **AI explains. Code decides.**
> *Samjho* (समझो, Hindi): "understand".

A lab report is a page of numbers, units and abbreviations, and the person it belongs to usually reads it alone, anxious, days before seeing a doctor. Samjho turns it into plain language **without ever diagnosing**.

Upload a PDF or photo, paste the text, or type the values. You **check every value** we read. Then **code** compares each result with the range **printed on your own report** (never a generic "normal"), a **reviewed glossary** explains 48 common tests, AI explains only the rest, and a **Safety Guard** removes any AI sentence that diagnoses, prescribes, recommends treatment, dismisses a result or alarms. You leave with neutral **questions for your doctor**.

**Live app:** https://samjho.vercel.app · **Stack:** Python 3.12, FastAPI, Pydantic v2, pypdf, Gemini (google-genai, reads photos) with Groq as text backup, vanilla JS modules, Vercel

| Your results, explained calmly | Phone, dark mode |
|---|---|
| ![Summary card: 8 of 14 within range, 6 outside, Safety Guard passed, then result cards with range bars](docs/result.png) | ![The same result on a 390 px phone in dark mode](docs/mobile-dark.png) |

---

## The brief, clause by clause

| The challenge asks for | Where Samjho does it |
|---|---|
| Upload a PDF or image | Drop zone: text PDFs are read **by code** (`pypdf` + a line parser, no AI). Photos and scans are read by Gemini vision, which copies rows only. Type and magic bytes are checked in the browser and again on the server. |
| ...or enter test names, values, units and ranges | "Type values" tab and the editable **Check what we read** table. Paste-text also works. |
| Plain-language explanations of terms and what each test measures | Each card has "What is X?" with what it measures and why it's ordered, from a **48-test glossary adapted from MedlinePlus (NIH)**, linked to the source. Unknown tests get an AI explanation labelled *AI-written · safety-checked*. "Words on your report" decodes units and flags (g/dL, µIU/mL, H, L...). |
| Readable summary table, inside vs outside the **range supplied by the report** | `app/core/ranges.py` parses "12.0 - 15.5", "< 200", "Up to 5.7", "> 40" and word results, and decides **Within, Above, Below, Differs or No range printed**, with symbol + word + colour (never colour alone). It never substitutes its own range. Filter chips: All, Outside, Within. |
| Neutral questions for the doctor | Generated **by code** from the results (critical-flagged first), tickable, plus your own; included when you copy or print. |
| Privacy controls: explain data handling, offer delete | Privacy panel says exactly what happens; nothing is stored or logged server-side; **Delete everything now** wipes the page. |
| MVP: extract name, result, unit, range | `ReportRow` (strict Pydantic) from every input path. |
| MVP: explanation per test + summary | Every card + a neutral summary sentence that always points to a doctor. |
| MVP: clear medical disclaimer | Always visible on the result, in the footer, the print-out and the copied text. |
| Optional: multiple languages + text-to-speech | Hindi and Telugu (AI translation of the **already-checked** English, labelled), **Read aloud** with the browser's own voices (`hi-IN`, `te-IN`, `en-IN`). |
| Optional: compare two reports | Matched **by test and unit only**; different units are never compared; changes described as "went up/down", never better/worse. The sample includes an earlier report. |
| Optional: export to share | Print or save as PDF (print stylesheet), Copy summary, native Share. |
| **SAFETY**: must not diagnose, prescribe, recommend treatment or tell a user to ignore a result | The **Safety Guard** (`app/core/safety.py`): 7 sentence rules + 1 result rule, run on every AI sentence; violating sentences are removed and counted, and the count is shown to the user ("8 rules · 4 AI sentences checked · 0 removed"). If the lab itself flags a value critical, Samjho quotes it and says "contact your doctor promptly". |

## Why it's built this way

- **Code decides every status.** An LLM must never be the thing that says "your sugar is high". Statuses come from arithmetic on the report's own range, tested with Hypothesis property tests.
- **AI is kept on a short leash.** It does exactly three jobs: copy rows from a photo, explain tests the glossary doesn't know, translate checked text. Every answer is schema-validated, and every sentence passes the Safety Guard.
- **Works with no AI at all.** With no keys, typed, pasted and text-PDF reports still get statuses, explanations, questions and comparisons ("Code-only mode"). The browser tests run this way.
- **Calm by design.** Outside-range values are amber, not red; red is reserved for values the lab itself marks critical. We never say "normal" or "healthy", only "within the range printed on your report".

## Verification (reproduce with `make check`)

| Gate | Result |
|---|---|
| Python tests (pytest + Hypothesis) | **125 passed**, **98.6% branch coverage** (gate 95%) |
| Browser tests (Playwright + axe-core WCAG 2.2 AA) | **9 passed, 0 violations**: light, dark, 360 px phone, 320 px + forced colours |
| JS unit tests (node:test) | 4 passed |
| Types | mypy `--strict` clean; tsc `checkJs` strict clean |
| Lint | ruff (incl. security `S`, complexity ≤ 8), ESLint (≤ 200 lines/file, ≤ 30 lines/function, complexity ≤ 8, no `innerHTML`) |
| Supply chain | pip-audit, npm audit, CodeQL on every push |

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
app/core/textparse.py  report text -> rows, no AI
app/core/files.py      upload checks (MIME + magic bytes + size) and local PDF text
app/core/ai.py         the only place AI is called; prompts live in prompts/
app/core/service.py    read and explain journeys
app/data/glossary.json 48 reviewed tests + unit/term decoder
public/                the app (vanilla ES modules, CSP-safe DOM helpers)
```

More detail: [SECURITY](SECURITY.md) · [TESTING](TESTING.md) · [ACCESSIBILITY](ACCESSIBILITY.md) · [DESIGN](DESIGN.md) · [CODE_QUALITY](CODE_QUALITY.md) · [EFFICIENCY](EFFICIENCY.md) · [PROMPTS](PROMPTS.md)

*Samjho is an educational tool, not a medical device. It does not diagnose, prescribe or recommend treatment.*
