# Efficiency

- **AI only when needed.** Text PDFs, pasted text and typed values are parsed by code. 49 common tests are explained from the glossary with zero AI calls, in all three languages. A typical report needs **0–1 AI calls**; unknown tests are explained in **one batched call**.
- **Caching.** AI explanations are kept in a bounded LRU cache (256 names), so repeated tests cost nothing; cached text is still re-checked by the guard.
- **Fast models, hard timeouts.** Gemini Flash-Lite (temperature 0 for reading a report, 0.4 for wording an explanation) with a 25 s read timeout; Groq as automatic backup; a circuit breaker rests a failing provider for 30 s instead of waiting on it again.
- **Measured locally:** sample explained in under 50 ms in code-only mode, Hindi and Telugu included (fixed text, no AI call); photo reading about 2.6 s.
- **Small, dependency-free frontend.** No framework, no build step; self-hosted variable fonts with preload; SVG range bars, no chart library.
- **Bounded work.** Max 80 rows, 10 PDF pages, 3 MB files, 50,000 characters of pasted text, 200 characters and 24 tokens per parsed line, 20,000 characters of text to AI. PDF and text parsing run off the event loop (`asyncio.to_thread`), so one large upload never stalls other users.
- **Caching that fits the data.** Fonts are cached for a year (immutable), CSS and JS for an hour; every `/api/` answer is `Cache-Control: no-store`, because it carries health data.
