"""Read an offer letter (PDF or text) into Offer fields, without AI.

This is the fallback reader. The AI reader (if configured) must pass the same
checks: every number it returns has to appear in the letter.
"""
from __future__ import annotations

import io
import re

AMOUNT = r"(?:rs\.?|inr|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(lpa|lakh|lakhs|l)?"

LABELS = {
    "ctc": [r"total\s+(?:annual\s+)?(?:ctc|cost to company)", r"cost to company\s*\(ctc\)", r"\bctc\b", r"cost to company"],
    "basic": [r"basic(?:\s+salary|\s+pay)?"],
    "hra": [r"house rent allowance", r"\bhra\b"],
    "special": [r"special allowance"],
    "variable": [r"variable(?:\s+pay)?", r"performance (?:bonus|pay|variable pay)"],
    "joining_bonus": [r"joining bonus", r"sign[- ]on bonus"],
    "employer_pf": [r"employer(?:'s)?\s+(?:contribution\s+to\s+)?pf", r"employer pf contribution", r"provident fund"],
    "gratuity_in_ctc": [r"gratuity"],
    "insurance": [r"(?:group\s+)?(?:medical\s+|health\s+)?insurance"],
}

STATES = ["karnataka", "maharashtra", "telangana", "west bengal", "gujarat", "tamil nadu",
          "delhi", "haryana", "uttar pradesh"]
CITY_STATE = {"bengaluru": "karnataka", "bangalore": "karnataka", "pune": "maharashtra",
              "mumbai": "maharashtra", "hyderabad": "telangana", "kolkata": "west bengal",
              "chennai": "tamil nadu", "ahmedabad": "gujarat", "gurugram": "haryana",
              "gurgaon": "haryana", "noida": "uttar pradesh", "new delhi": "delhi"}


def clean_company(name: str) -> str:
    name = re.sub(r"\s+(private limited|pvt\.? ltd\.?|limited|ltd\.?)\.?$", "", name.strip(), flags=re.I)
    return name.title() if name.isupper() else name


def to_rupees(num: str, unit: str | None) -> float:
    value = float(num.replace(",", ""))
    if unit and unit.lower() in ("lpa", "lakh", "lakhs", "l"):
        value *= 100_000
    return value


def _first_amount_after(label_re: str, line: str) -> float | None:
    m = re.search(label_re + r"[^0-9₹]*?" + AMOUNT, line, flags=re.I)
    if not m:
        return None
    return to_rupees(m.group(1), m.group(2))


def pdf_to_text(data: bytes) -> str:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def parse_text(text: str) -> dict:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    low = text.lower()
    out: dict = {}
    found: list[str] = []

    for field, patterns in LABELS.items():
        for line in lines:
            if field == "variable" and "joining" in line.lower():
                continue
            if field == "basic" and "contribution" in line.lower():
                continue
            val = None
            for p in patterns:
                val = _first_amount_after(p, line)
                if val is not None:
                    break
            if val is not None and val > 0:
                if field == "ctc" and "ctc" in out:
                    continue
                out[field] = val
                found.append(field)
                break

    # Prefer an explicit "Total CTC" line if present.
    for line in lines:
        if re.search(r"total\s+(?:annual\s+)?(?:ctc|cost to company)", line, re.I):
            v = _first_amount_after(r"total\s+(?:annual\s+)?(?:ctc|cost to company)", line)
            if v:
                out["ctc"] = v

    if "employer_pf" in out:
        out["employer_pf_in_ctc"] = True
        # Keep the stated amount only if it looks annual (a monthly figure would be tiny).
        if not (out.get("ctc") and 0.01 * out["ctc"] <= out["employer_pf"] <= 0.15 * out["ctc"]):
            out.pop("employer_pf")
    else:
        out["employer_pf_in_ctc"] = False

    if "joining_bonus" in out:
        jb_line = next((l for l in lines if re.search(r"joining bonus|sign[- ]on bonus", l, re.I)), "")
        out["joining_bonus_in_ctc"] = bool(re.search(r"part of ctc|included in ctc|in ctc", jb_line, re.I))
        m = re.search(r"(?:joining bonus|sign[- ]on bonus)[^.]*?within\s+(\d+)\s+months", low)
        if m:
            out["clawback_months"] = int(m.group(1))

    # Service bond: an amount and a period in the same sentence.
    for sent in re.split(r"(?<=[.!?])\s+|\n", text):
        if re.search(r"service agreement|service bond|\bbond\b|training cost", sent, re.I) and not re.search(r"no (?:service )?bond", sent, re.I):
            months = re.search(r"(\d+)\s+months", sent, re.I)
            amt = re.search(r"(?:rs\.?|inr|₹)\s*([0-9][0-9,]*)", sent, re.I)
            if months and amt:
                out["bond_months"] = int(months.group(1))
                out["bond_amount"] = to_rupees(amt.group(1), None)
                found.append("bond")
                break

    # Fees or deposits asked from the candidate.
    for sent in re.split(r"(?<=[.!?])\s+|\n", text):
        if re.search(r"\b(pay|deposit|fee|fees|registration charge)\b", sent, re.I) and re.search(r"deposit|fee|registration", sent, re.I):
            amt = re.search(r"(?:rs\.?|inr|₹)\s*([0-9][0-9,]*)", sent, re.I)
            if amt:
                out["fee_asked"] = to_rupees(amt.group(1), None)
                found.append("fee")
                break

    emails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    if emails:
        out["hr_email"] = emails[-1].rstrip(".")

    out["interview_held"] = not re.search(r"no interview|without (?:an |any )?interview|interview is not required", low)

    state = next((s for s in STATES if s in low), None)
    if not state:
        state = next((st for city, st in CITY_STATE.items() if city in low), None)
    if state:
        out["state"] = state.title()

    first = lines[0] if lines else ""
    if first and first.isupper():
        out["company"] = clean_company(first)

    role = re.search(r"(?:position|post|role) of ([A-Z][\w ]+?)(?: \(| at |\.|,)", text)
    if role:
        out["role"] = role.group(1).strip()

    return {"fields": out, "found": found, "numbers_in_text": _numbers(text)}


def _numbers(text: str) -> list[float]:
    nums = []
    for m in re.finditer(AMOUNT, text, flags=re.I):
        try:
            nums.append(to_rupees(m.group(1), m.group(2)))
        except ValueError:
            pass
    return nums


def numbers_appear(fields: dict, text: str) -> list[str]:
    """Names of money fields whose value is NOT in the letter (used to check AI output).

    A figure counts as present if it is written in the letter, or is 12 times a
    monthly figure written in the letter.
    """
    money = ["ctc", "basic", "hra", "special", "variable", "joining_bonus", "gratuity_in_ctc",
             "insurance", "bond_amount", "fee_asked", "employer_pf"]
    nums = _numbers(text)
    present = set(round(n) for n in nums) | set(round(n * 12) for n in nums)
    return [k for k in money if fields.get(k) and round(fields[k]) not in present]
