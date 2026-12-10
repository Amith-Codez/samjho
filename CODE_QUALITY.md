# Code quality

## Structure
| Layer | Modules | Rule |
|---|---|---|
| HTTP | `app/main.py`, `app/api/routes.py`, `app/security/middleware.py` | Routes stay thin: validate, call the service, return a model. |
| Journeys | `app/core/service.py` | `read()` and `explain()` compose the pure functions below; nothing else does I/O. |
| Pure core | `ranges`, `textparse`, `analyse`, `glossary`, `summary`, `questions`, `compare`, `safety`, `i18n` | No network, no globals that change, fully unit-tested. |
| AI boundary | `app/core/ai.py`, `app/llm/client.py`, `prompts/` | The only code that talks to a model. Core code depends on a `Chain` protocol, not a vendor SDK, so tests pass a scripted fake. |
| Data | `app/data/glossary.json`, `app/data/i18n/` | Content lives in reviewed data files, not in branches of code. |
| Frontend | `public/js/` (one ES module per concern), `public/js/result/` (one module per result section) | No framework, no build step, CSP-safe DOM helper. |

## Enforced in CI
- **Python:** ruff (pycodestyle, pyflakes, isort, bugbear, pyupgrade, naming, pylint, security `S`, simplify, cyclomatic complexity ≤ 8), `ruff format`, mypy `--strict`.
- **JavaScript:** ESLint with at most 200 lines per file, 30 lines per function, complexity 8 and nesting depth 3, and no `innerHTML`; `// @ts-check` on every file, checked by `tsc --checkJs` in strict mode. Shared API shapes are JSDoc types in `public/js/types.js`.
- **Size:** the largest Python module is under 300 lines and the largest JS module is 150 lines.

## Principles
| Principle | Where |
|---|---|
| Functional core, imperative shell | Every status, summary, question and comparison is a pure function. I/O lives only in `service.py`, `files.py` and `llm/`. |
| Single source of truth | Safety rule labels, status words and UI labels come from the API (`/api/about`, `labels`), so the UI can't drift from the code that enforces them. |
| Data over branches | The glossary, translations and safety rules are tables. Adding a test or a language is a data change. |
| Strict boundaries | Pydantic v2 models are frozen, with `extra="forbid"` and explicit length caps. AI output is schema-validated before use. |
| Fail safe | AI down means code-only mode, not an error page. Unknown inputs are listed, never guessed. |

Docstrings explain **why**, not what. Names say what a function decides, for example `status_of`, `points_to_care`, `explainable`.
