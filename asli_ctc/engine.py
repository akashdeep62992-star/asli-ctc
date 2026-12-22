"""The in-hand engine. Plain arithmetic, no AI.

All money is in rupees per year unless the name says monthly.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

from . import rules


@dataclass
class Offer:
    company: str = ""
    role: str = ""
    state: str = ""
    ctc: float = 0
    # Fixed pay that reaches your bank account every month.
    basic: float = 0
    hra: float = 0
    special: float = 0
    other_fixed: float = 0
    # Paid later or only if conditions are met.
    variable: float = 0
    variable_payout: float = 1.0       # share of variable you expect to get
    joining_bonus: float = 0
    joining_bonus_in_ctc: bool = False
    clawback_months: int = 0           # repay joining bonus if you leave before this
    # Costs the company counts in CTC that never reach your account.
    employer_pf_in_ctc: bool = True
    pf_capped: bool = True             # PF on min(wages, ceiling) or on full wages
    employer_pf: float = 0             # annual employer PF as written in the letter, if given
    gratuity_in_ctc: float = 0         # amount shown in the breakup
    insurance: float = 0
    other_benefits: float = 0
    # Exit terms and offer hygiene.
    bond_amount: float = 0
    bond_months: int = 0
    fee_asked: float = 0
    hr_email: str = ""
    interview_held: bool = True
    notes: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "Offer":
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    @property
    def fixed(self) -> float:
        return self.basic + self.hra + self.special + self.other_fixed


def fill_breakup(o: Offer) -> Offer:
    """If the letter gives only CTC, estimate a typical breakup and say so."""
    if o.fixed > 0 or o.ctc <= 0:
        return o
    # Typical fresher structure: basic about half of fixed pay (Labour Code 50% rule),
    # HRA 40% of basic, the rest special allowance.
    pf_guess = 0.0
    budget = o.ctc - o.variable - o.insurance - o.other_benefits
    if o.joining_bonus_in_ctc:
        budget -= o.joining_bonus
    basic = budget * 0.45
    if o.employer_pf_in_ctc:
        pf_guess = rules.PF_RATE * min(basic / 12, rules.PF_WAGE_CEILING) * 12 if o.pf_capped else rules.PF_RATE * basic
    o.gratuity_in_ctc = o.gratuity_in_ctc or 0
    fixed = budget - pf_guess - o.gratuity_in_ctc
    o.basic = round(fixed * 0.5)
    o.hra = round(o.basic * 0.4)
    o.special = round(fixed - o.basic - o.hra)
    o.notes.append("The letter had no salary breakup, so the split between basic, HRA and special allowance is estimated.")
    return o


def pf_wages_monthly(o: Offer) -> float:
    """Monthly wages for PF, with the Code on Wages 50% add-back."""
    total = o.fixed / 12
    basic = o.basic / 12
    excluded = total - basic
    cap = rules.WAGES_EXCLUSION_CAP * total
    wages = basic + max(0.0, excluded - cap)
    return wages


def employee_pf_annual(o: Offer) -> float:
    if o.employer_pf_in_ctc and o.employer_pf > 0:
        # The letter states the PF amount; the employee share is on the same base.
        return o.employer_pf
    wages = pf_wages_monthly(o)
    base = min(wages, rules.PF_WAGE_CEILING) if o.pf_capped else wages
    return rules.PF_RATE * base * 12


def professional_tax_annual(state: str, gross_monthly: float) -> tuple[float, bool]:
    """Returns (amount, known_state)."""
    key = (state or "").strip().lower()
    if key not in rules.PROFESSIONAL_TAX:
        return 0.0, False
    threshold, amount = rules.PROFESSIONAL_TAX[key]
    return (float(amount) if gross_monthly > threshold else 0.0), True


def income_tax(taxable: float) -> float:
    """New-regime tax with rebate, marginal relief and 4% cess."""
    taxable = max(0.0, taxable)
    tax = 0.0
    lower = 0.0
    for upper, rate in rules.TAX_SLABS:
        if taxable > lower:
            tax += (min(taxable, upper) - lower) * rate
        lower = upper
    if taxable <= rules.REBATE_LIMIT:
        tax = max(0.0, tax - rules.REBATE_MAX)
    else:
        # Marginal relief: tax cannot exceed the income above the rebate limit.
        tax = min(tax, taxable - rules.REBATE_LIMIT)
    return round(tax * (1 + rules.CESS))


def gratuity_estimate(o: Offer) -> float:
    return o.gratuity_in_ctc


def employer_pf_annual(o: Offer) -> float:
    if not o.employer_pf_in_ctc:
        return 0.0
    return employee_pf_annual(o)  # employer matches 12% on the same base


def ctc_check(o: Offer) -> dict:
    """Do the parts add up to the CTC on the letter?"""
    parts = (
        o.fixed + o.variable + employer_pf_annual(o) + o.gratuity_in_ctc
        + o.insurance + o.other_benefits
        + (o.joining_bonus if o.joining_bonus_in_ctc else 0)
    )
    gap = o.ctc - parts if o.ctc else 0.0
    ok = o.ctc == 0 or abs(gap) <= max(1_000, 0.01 * o.ctc)
    return {"parts_total": round(parts), "gap": round(gap), "adds_up": ok}


def calculate(o: Offer) -> dict:
    o = fill_breakup(o)
    gross_monthly_fixed = o.fixed / 12
    variable_paid = o.variable * o.variable_payout
    gross_received = o.fixed + variable_paid + o.joining_bonus

    pf = employee_pf_annual(o)
    pt, pt_known = professional_tax_annual(o.state, gross_monthly_fixed)
    taxable = gross_received - rules.STANDARD_DEDUCTION  # PT is not deductible in the new regime
    tax = income_tax(taxable)

    # A normal month: fixed pay only, with the tax on fixed pay spread over 12 months.
    # Tax on variable pay and the joining bonus is cut in the month they are paid.
    tax_regular = income_tax(o.fixed - rules.STANDARD_DEDUCTION)
    monthly_inhand = gross_monthly_fixed - pf / 12 - pt / 12 - tax_regular / 12
    year1_cash = gross_received - pf - pt - tax

    not_in_pocket = {
        "employer_pf": round(employer_pf_annual(o)),
        "gratuity": round(o.gratuity_in_ctc),
        "insurance": round(o.insurance),
        "other_benefits": round(o.other_benefits),
        "variable_not_paid": round(o.variable - variable_paid),
    }

    notes = list(o.notes)
    if not pt_known and o.state:
        notes.append(f"Professional tax for '{o.state}' is not in the tool yet, so it is taken as zero.")
    if not o.state:
        notes.append("No work state given, so professional tax (up to Rs 2,500 a year) is taken as zero.")
    if gross_received > rules.SURCHARGE_FROM:
        notes.append("Income above Rs 50 lakh: surcharge is not modelled.")

    return {
        "offer": asdict(o),
        "ctc": round(o.ctc),
        "ctc_div_12": round(o.ctc / 12) if o.ctc else 0,
        "monthly_inhand": round(monthly_inhand),
        "year1_cash": round(year1_cash),
        "annual": {
            "fixed": round(o.fixed),
            "variable_expected": round(variable_paid),
            "joining_bonus": round(o.joining_bonus),
            "employee_pf": round(pf),
            "professional_tax": round(pt),
            "income_tax": round(tax),
            "taxable_income": round(max(0.0, taxable)),
        },
        "not_in_pocket": not_in_pocket,
        "ctc_check": ctc_check(o),
        "exit": exit_costs(o, round(monthly_inhand)),
        "notes": notes,
    }


def exit_costs(o: Offer, monthly_inhand: float, horizon: int = 36) -> list[dict]:
    """What leaving in month m costs, and what you'd have earned by then."""
    rows = []
    for m in range(1, horizon + 1):
        bond = o.bond_amount if (o.bond_months and m < o.bond_months) else 0.0
        clawback = o.joining_bonus if (o.clawback_months and m < o.clawback_months) else 0.0
        earned = monthly_inhand * m
        rows.append({
            "month": m,
            "bond": round(bond),
            "clawback": round(clawback),
            "exit_cost": round(bond + clawback),
            "earned_so_far": round(earned),
            "net_if_leave": round(earned - bond - clawback),
        })
    return rows
