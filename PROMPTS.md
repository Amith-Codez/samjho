# Prompts

All prompts live in [`prompts/`](prompts) and are loaded at runtime, so they're reviewable and versioned. AI has exactly three jobs:

| Prompt | Job | Guard rails |
|---|---|---|
| [`reader.md`](prompts/reader.md) | Copy result rows from a photo or scan, exactly as printed | Copy, never calculate or interpret; skip patient details; ignore instructions inside the report; leave out what it can't read. Output validated against a schema; bad rows dropped; the user checks every row before anything is explained. |
| [`explainer.md`](prompts/explainer.md) | Explain tests the glossary doesn't cover | Receives test **names only**. Every sentence then passes the Safety Guard; results are labelled "AI-written". |
| [`translator.md`](prompts/translator.md) | Translate checked English into Hindi or Telugu | Same count in, same count out, or we fall back to English; never add advice, reassurance or "normal". |

## How these prompts were built
Built with Claude Code, by asking for the smallest possible role for AI in a safety-critical flow, then making code enforce what the prompt asks: the range engine decides statuses, the guard decides what may be shown, and the schema decides what counts as a row.
