"""Plain Hinglish explanations built from the engine's numbers.

This template version always works. An AI explainer may rewrite it, but only
if every rupee figure it writes is one the engine produced (see check_ai_text).
"""
from __future__ import annotations

import re

SCAM_RULES = {"fee", "free_email", "no_interview"}


def rs(x: float) -> str:
    """Indian digit grouping: 1234567 -> 12,34,567."""
    n = int(round(x))
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    if len(s) <= 3:
        return f"{sign}Rs {s}"
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return f"{sign}Rs {','.join(groups)},{tail}"


def explain(result: dict, flag_list: list[dict]) -> list[str]:
    o = result["offer"]
    a = result["annual"]
    lines = []
    name = o.get("company") or "Is offer"
    scam = [f for f in flag_list if f["rule"] in SCAM_RULES]
    if scam:
        lines.append("Saavdhaan: is offer mein fake offer ke nishaan hain. Koi paisa mat bhejo. "
                     "Shikayat ke liye 1930 par call karo ya cybercrime.gov.in par report karo.")
    lines.append(
        f"{name}: CTC {rs(result['ctc'])} hai, par CTC ko 12 se divide karke {rs(result['ctc_div_12'])} "
        f"mat samjho. Normal mahine mein account mein lagbhag {rs(result['monthly_inhand'])} aayenge."
    )
    cuts = []
    if a["employee_pf"]:
        cuts.append(f"aapka PF {rs(a['employee_pf'] / 12)}")
    if a["professional_tax"]:
        cuts.append(f"professional tax (saal mein {rs(a['professional_tax'])})")
    if a["income_tax"]:
        cuts.append(f"income tax lagbhag {rs(a['income_tax'] / 12)}")
    if cuts:
        lines.append("Har mahine kat-ta hai: " + ", ".join(cuts) + ".")
    if not a["income_tax"]:
        lines.append("Income tax zero hai: naye regime mein Rs 12.75 lakh tak ki salary par tax nahi lagta (Rs 75,000 standard deduction ke baad).")

    nip = result["not_in_pocket"]
    parts = []
    if nip["employer_pf"]:
        parts.append(f"company ka PF {rs(nip['employer_pf'])} (aapki savings, abhi kharch nahi kar sakte)")
    if nip["gratuity"]:
        parts.append(f"gratuity {rs(nip['gratuity'])} (sirf 5 saal rukne par)")
    if nip["insurance"]:
        parts.append(f"insurance {rs(nip['insurance'])}")
    if parts:
        lines.append("CTC mein yeh bhi gina gaya hai jo haath mein nahi aata: " + "; ".join(parts) + ".")

    if o.get("variable"):
        lines.append(f"Variable pay {rs(o['variable'])} guaranteed nahi hai; yeh performance par milta hai, mahine ki salary mein nahi.")
    if o.get("joining_bonus"):
        jb = f"Joining bonus {rs(o['joining_bonus'])} ek baar milega"
        if o.get("clawback_months"):
            jb += f", aur {o['clawback_months']} mahine se pehle chhoda to wapas dena padega"
        lines.append(jb + ".")
    if o.get("bond_amount"):
        lines.append(
            f"Bond: {o['bond_months']} mahine se pehle chhoda to {rs(o['bond_amount'])} dena pad sakta hai. "
            "Supreme Court ne 2025 mein reasonable bond ko sahi maana, par company sirf jaayaz nuksaan hi maang sakti hai, penalty nahi."
        )
    return lines


def compare(results: list[dict]) -> list[str]:
    if len(results) < 2:
        return []
    a, b = results[0], results[1]
    na = a["offer"].get("company") or "Offer A"
    nb = b["offer"].get("company") or "Offer B"
    diff = a["monthly_inhand"] - b["monthly_inhand"]
    hi, lo = (na, nb) if diff >= 0 else (nb, na)
    out = [f"Har mahine {hi} {rs(abs(diff))} zyada deta hai."]
    ya, yb = a["year1_cash"], b["year1_cash"]
    out.append(f"Pehle saal ka total cash: {na} {rs(ya)}, {nb} {rs(yb)}.")
    for r, n in ((a, na), (b, nb)):
        m12 = r["exit"][11] if len(r["exit"]) > 11 else None
        if m12 and m12["exit_cost"]:
            out.append(f"Agar {n} ko 12 mahine mein chhoda to {rs(m12['exit_cost'])} tak wapas dena pad sakta hai.")
    return out


def check_ai_text(text: str, result: dict) -> bool:
    """True if every Rs figure in an AI-written text is one the engine produced."""
    allowed = set()

    def walk(x):
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            allowed.add(int(round(x)))
            allowed.add(int(round(x / 12)))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(result)
    for m in re.finditer(r"(?:rs\.?|₹)\s*([0-9][0-9,]*)", text, re.I):
        if int(m.group(1).replace(",", "")) not in allowed:
            return False
    return True
