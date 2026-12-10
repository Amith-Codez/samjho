# Prompts

All prompts live in [`prompts/`](prompts) and are loaded at runtime, so they're reviewable and versioned. At runtime AI has exactly two jobs:

| Prompt | Job | Guard rails |
|---|---|---|
| [`reader.md`](prompts/reader.md) | Copy result rows from a photo or scan, exactly as printed | Copy, never calculate or interpret; skip patient details; ignore instructions inside the report; leave out what it can't read. Output validated against a schema; bad rows dropped; the user checks every row before anything is explained. |
| [`explainer.md`](prompts/explainer.md) | Explain tests the glossary doesn't cover | Receives test **names only**, and only names that look like a test (at most 40 characters and 6 words, plain characters), so a sentence smuggled into a "name" is never sent. It returns nothing for non-tests. Every sentence then passes the Safety Guard; results are labelled "AI-written". |

**No runtime translation.** Hindi and Telugu text is translated **once, at build time**, by [`scripts/translate.py`](scripts/translate.py), and frozen in [`app/data/i18n/`](app/data/i18n). `tests/test_review_fixes.py` checks that every placeholder survived, that the text is in the right script, and that no word for "normal" or "healthy" appears. Numbers are filled in by code at runtime, so a model never sees or rewrites them. AI-written explanations stay in English, because the Safety Guard's rules read English, and a sentence the rules can't read is never shown.

## How these prompts were built
Built with Claude Code, by asking for the smallest possible role for AI in a safety-critical flow, then making code enforce what the prompt asks: the range engine decides statuses, the guard decides what may be shown, and the schema decides what counts as a row.
