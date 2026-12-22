"""AI offer reader on Adaption's hosted API, behind the same checks as the regex reader.

The AI only reads. Every money figure it returns must appear in the letter, or it
is thrown away. If the key is missing, the call fails, or the CTC does not check
out, the regex reader's answer is used. The engine still does all the maths.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from . import parse

API_URL = "https://api.prod.adaptionlabs.ai/api/v1/chat/completions"
DEFAULT_MODEL = "gemma-4-26b-a4b-it"
TIMEOUT = 25

MONEY = ["ctc", "basic", "hra", "special", "variable", "joining_bonus", "gratuity_in_ctc",
         "insurance", "bond_amount", "fee_asked", "employer_pf"]
INTS = ["bond_months", "clawback_months"]
BOOLS = ["employer_pf_in_ctc", "joining_bonus_in_ctc", "interview_held"]
STRS = ["company", "role", "state", "hr_email"]

PROMPT = """You read Indian campus job offer letters. Return ONLY a JSON object with these keys
(use null when the letter does not say):
company, role, state (Indian state of the work location), hr_email,
ctc, basic, hra, special, variable, joining_bonus, gratuity_in_ctc, insurance  (ANNUAL rupees as plain numbers,
  convert "6 LPA" to 600000 and monthly figures to annual only if the letter gives no annual figure),
employer_pf (ANNUAL employer PF contribution in rupees, if the letter gives it),
employer_pf_in_ctc (true if the employer PF share is part of the CTC),
joining_bonus_in_ctc (true if the joining bonus is counted inside the CTC),
clawback_months (months within which the joining bonus must be repaid on leaving),
bond_amount (rupees payable for leaving before the bond period), bond_months,
fee_asked (any fee or deposit the candidate is asked to pay),
interview_held (false only if the letter says there was no interview).
Copy numbers exactly as written in the letter. Do not calculate anything else."""


def _load_dotenv() -> None:
    env = Path(__file__).resolve().parent.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def api_key() -> str | None:
    _load_dotenv()
    return os.environ.get("ADAPTION_API_KEY") or None


def call_model(text: str, key: str) -> dict:
    body = {
        "model": os.environ.get("ADAPTION_MODEL", DEFAULT_MODEL),
        "messages": [{"role": "system", "content": PROMPT},
                     {"role": "user", "content": text[: parse_max()]}],
        "response_format": {"type": "json_object"},
        "temperature": 0,
        "max_tokens": 800,
    }
    req = urllib.request.Request(API_URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        data = json.loads(r.read())
    content = data["choices"][0]["message"]["content"]
    content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    return json.loads(content)


def parse_max() -> int:
    return 12_000


def clean(raw: dict) -> dict:
    """Keep only known keys with the right types."""
    out: dict = {}
    for k in MONEY:
        v = raw.get(k)
        if isinstance(v, str):
            v = v.replace(",", "").replace("Rs", "").replace("₹", "").strip()
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        if v > 0:
            out[k] = v
    for k in INTS:
        try:
            v = int(raw.get(k))
            if v > 0:
                out[k] = v
        except (TypeError, ValueError):
            pass
    for k in BOOLS:
        if isinstance(raw.get(k), bool):
            out[k] = raw[k]
    for k in STRS:
        if isinstance(raw.get(k), str) and raw[k].strip():
            out[k] = raw[k].strip()[:120]
    if "company" in out:
        out["company"] = parse.clean_company(out["company"])
    return out


AI_READS_PER_HOUR = 20
_recent: dict[str, list[float]] = {}


def allow(client: str, now: float | None = None) -> bool:
    """Simple per-visitor limit so a public link cannot burn through the credits."""
    import time
    now = now or time.time()
    hits = [t for t in _recent.get(client, []) if now - t < 3600]
    if len(hits) >= AI_READS_PER_HOUR:
        _recent[client] = hits
        return False
    hits.append(now)
    _recent[client] = hits
    if len(_recent) > 5000:
        _recent.clear()
    return True


def read_offer(text: str, caller=call_model, client: str = "local") -> dict:
    """Return the regex result, improved by checked AI fields when a key is set."""
    base = parse.parse_text(text)
    base["reader"] = "regex"
    key = api_key()
    if not key:
        return base
    if not allow(client):
        base["ai_error"] = "AI reading limit reached for now, used the built-in reader."
        return base
    try:
        ai = clean(caller(text, key))
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError):
        base["ai_error"] = "AI reader unavailable, used the built-in reader."
        return base

    if ai.get("hr_email") and ai["hr_email"].lower() not in text.lower():
        ai.pop("hr_email")
    rejected = parse.numbers_appear(ai, text)
    for k in rejected:
        ai.pop(k, None)
    if "ctc" not in ai:
        base["ai_rejected"] = rejected
        base["ai_error"] = "AI could not find a CTC that appears in the letter, used the built-in reader."
        return base

    fields = dict(base["fields"])
    fields.update(ai)
    base["fields"] = fields
    base["reader"] = "ai"
    base["ai_fields"] = sorted(ai)
    base["ai_rejected"] = rejected
    return base
