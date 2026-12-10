# Efficiency

- **AI only when needed.** Text PDFs, pasted text and typed values are parsed by code. 48 common tests are explained from the glossary with zero AI calls. A typical report needs **0–1 AI calls**; unknown tests are explained in **one batched call**.
- **Caching.** AI explanations are kept in a bounded LRU cache (256 names), so repeated tests cost nothing; cached text is still re-checked by the guard.
- **Fast models, hard timeouts.** Gemini Flash-Lite at temperature 0 with a 25 s read timeout; Groq as automatic backup; a circuit breaker rests a failing provider for 30 s instead of waiting on it again.
- **Measured locally:** sample explained in under 50 ms in code-only mode; Hindi translation about 1.7 s; photo reading about 2.6 s.
- **Small, dependency-free frontend.** No framework, no build step; self-hosted variable fonts with preload; SVG range bars, no chart library.
- **Bounded work.** Max 80 rows, 10 PDF pages, 3 MB files, 20,000 characters of text to AI.
