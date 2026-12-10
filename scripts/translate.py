"""Build-time only: translate Samjho's fixed sentences into Hindi and Telugu, once.

Run with GEMINI_API_KEY set:  .venv/bin/python scripts/translate.py
The output is frozen in app/data/i18n/{hi,te}.json and checked by tests/test_i18n.py.
The app itself never calls AI to translate.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.i18n import EN  # noqa: E402

LANGS = {"hi": "Hindi", "te": "Telugu"}
RULES = """Translate each value of this JSON object from English into {lang} for patients reading their own lab report.
Rules:
- Simple, everyday {lang} that an older adult understands. Keep it calm and neutral.
- Keep every {{placeholder}} exactly as written, untranslated.
- Keep test names, abbreviations and units (TSH, HbA1c, mg/dL, MedlinePlus) in English letters.
- Never use a word meaning "normal" or "healthy" (in Hindi avoid सामान्य and स्वस्थ; in Telugu avoid సాధారణ and ఆరోగ్యకరమైన). "Common" means "seen often" (Hindi: आम; Telugu: తరచుగా కనిపిస్తాయి).
- Do not add, remove or soften meaning. No advice.
Return a JSON object with exactly the same keys."""


def source() -> dict[str, str]:
    glossary = json.loads((ROOT / "app/data/glossary.json").read_text(encoding="utf-8"))
    out = dict(EN)
    for test in glossary["tests"]:
        out[f"g_{test['id']}_what"] = test["what"]
        out[f"g_{test['id']}_why"] = test["why"]
    return out


def translate(client: genai.Client, texts: dict[str, str], lang: str) -> dict[str, str]:
    for _ in range(4):
        try:
            return _once(client, texts, lang)
        except json.JSONDecodeError:
            continue
    raise SystemExit("translation kept returning invalid JSON")


def _once(client: genai.Client, texts: dict[str, str], lang: str) -> dict[str, str]:
    config = types.GenerateContentConfig(
        system_instruction=RULES.format(lang=lang),
        response_mime_type="application/json",
        temperature=0.0,
    )
    resp = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=json.dumps(texts), config=config
    )
    data: dict[str, str] = json.loads(resp.text or "{}")
    return data


def check(src: dict[str, str], out: dict[str, str]) -> list[str]:
    problems = [k for k in src if k not in out]
    for key, text in src.items():
        if key in out and set(re.findall(r"\{\w+\}", text)) != set(
            re.findall(r"\{\w+\}", out[key])
        ):
            problems.append(f"{key}: placeholders changed")
    return problems


def main() -> None:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    src = source()
    for code, name in LANGS.items():
        path = ROOT / "app/data/i18n" / f"{code}.json"
        old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        out: dict[str, str] = {k: v for k, v in old.items() if k in src}  # keep reviewed text
        keys = [k for k in src if k not in out]
        for start in range(0, len(keys), 15):
            chunk = {k: src[k] for k in keys[start : start + 15]}
            out.update(translate(client, chunk, name))
        for _ in range(3):  # ask again for anything the model skipped or mangled
            bad = [k for k in src if k not in out or check({k: src[k]}, out)]
            if not bad:
                break
            out.update(translate(client, {k: src[k] for k in bad}, name))
        problems = check(src, out)
        if problems:
            raise SystemExit(f"{code}: {problems}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({k: out[k] for k in src}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
        print(code, len(out), "strings")


if __name__ == "__main__":
    main()
