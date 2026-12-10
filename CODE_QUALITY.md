# Code quality

- **Small, single-purpose modules.** Backend: ranges, glossary, safety, textparse, files, ai, analyse, summary, questions, compare, service; routes stay thin. Frontend: one ES module per concern (input, review, steps, tabs, each result section, speech).
- **Hard limits, enforced in CI.** ruff with complexity ≤ 8, pylint rules and security checks; ESLint with ≤ 200 lines per file, ≤ 30 lines per function, complexity ≤ 8.
- **Types everywhere.** mypy `--strict` for Python; `// @ts-check` + JSDoc checked by `tsc` for every JS file. Shared API shapes live in `public/js/types.js`.
- **Strict data models.** Pydantic v2, frozen, `extra="forbid"`, explicit length caps.
- **Dependency inversion for AI.** Core code depends on a `Chain` protocol, not a vendor SDK; tests pass a scripted fake.
- **One source of truth.** Safety rule labels come from the API, so the UI can't drift from the code that enforces them.
- **Docstrings explain why**, not what.
