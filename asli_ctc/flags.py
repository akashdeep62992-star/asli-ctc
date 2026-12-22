"""Red-flag rules. Each flag says what was found, why it matters and where the rule comes from."""
from __future__ import annotations

from . import rules
from .engine import Offer
from .explain import rs

RED, AMBER, INFO = "red", "amber", "info"


def _domain(email: str) -> str:
    email = (email or "").strip().lower()
    return email.rsplit("@", 1)[1] if "@" in email else ""


def check(o: Offer, result: dict) -> list[dict]:
    flags: list[dict] = []
    inhand = max(result["monthly_inhand"], 1)

    def add(level, rule, text, source=None):
        flags.append({"level": level, "rule": rule, "text": text, "source": source})

    # Signs of a fake offer (MHA / I4C and AICTE advisories).
    if o.fee_asked > 0:
        add(RED, "fee", f"The offer asks you to pay {rs(o.fee_asked)}. Real employers do not charge you to join.",
            rules.SOURCES["scam_mha"])
    dom = _domain(o.hr_email)
    if dom in rules.FREE_EMAIL_DOMAINS:
        add(RED, "free_email", f"The HR email is on {dom}, not a company domain.", rules.SOURCES["scam_mha"])
    if not o.interview_held:
        add(RED, "no_interview", "You got an offer without a proper interview.", rules.SOURCES["scam_mha"])

    # Money that is in the CTC but not in your pocket.
    if o.bond_amount > 0:
        months = o.bond_amount / inhand
        level = RED if months >= 3 else AMBER
        add(level, "bond",
            f"Service bond of {rs(o.bond_amount)} for {o.bond_months} months: "
            f"about {months:.1f} months of your in-hand pay if you leave early. "
            "The Supreme Court upheld a reasonable bond in 2025, but the company can only recover a fair amount, not a penalty.",
            rules.SOURCES["bond_sc"])
    if o.ctc and o.variable / o.ctc > 0.15:
        add(AMBER, "variable", f"{o.variable / o.ctc:.0%} of the CTC is variable pay, which is not guaranteed.")
    if o.joining_bonus and o.clawback_months:
        add(AMBER, "clawback", f"The {rs(o.joining_bonus)} joining bonus must be paid back if you leave within {o.clawback_months} months.")
    if o.joining_bonus_in_ctc and o.joining_bonus:
        add(AMBER, "one_time_in_ctc", "A one-time joining bonus is counted inside the CTC, so next year's CTC is lower.")
    if o.gratuity_in_ctc:
        add(INFO, "gratuity", f"{rs(o.gratuity_in_ctc)} of the CTC is gratuity, paid only if you stay 5 years.",
            rules.SOURCES["gratuity"])
    if result["not_in_pocket"]["employer_pf"]:
        add(INFO, "employer_pf", f"{rs(result['not_in_pocket']['employer_pf'])} a year of the CTC is the company's PF share. It is your savings, but you can't spend it now.",
            rules.SOURCES["pf"])

    check_ = result["ctc_check"]
    if not check_["adds_up"]:
        add(AMBER, "breakup", f"The breakup adds up to {rs(check_['parts_total'])}, not the {rs(o.ctc)} CTC on the letter. Ask HR what the missing {rs(check_['gap'])} is.")

    if o.ctc:
        gap = o.ctc / 12 - result["monthly_inhand"]
        add(INFO, "ctc_vs_inhand", f"CTC / 12 = {rs(o.ctc / 12)}, but a normal month pays {rs(result['monthly_inhand'])} ({rs(gap)} less).")
    return flags
