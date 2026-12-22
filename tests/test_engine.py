import pytest

from asli_ctc import engine, rules
from asli_ctc.engine import Offer


# --- income tax (new regime FY 2026-27) -------------------------------------

@pytest.mark.parametrize("taxable,expected", [
    (0, 0),
    (400_000, 0),
    (800_000, 0),            # 20,000 tax, fully rebated
    (1_200_000, 0),          # 60,000 tax, fully rebated (rebate limit)
    (1_210_000, 10_400),     # marginal relief: tax capped at 10,000 + 4% cess
    (1_600_000, 124_800),    # 120,000 + 4% cess
    (2_400_000, 312_000),    # 300,000 + 4% cess
])
def test_income_tax(taxable, expected):
    assert engine.income_tax(taxable) == expected


def test_salary_up_to_12_75_lakh_pays_no_tax():
    # 12.75 lakh gross - 75,000 standard deduction = 12 lakh taxable -> rebate covers it.
    assert engine.income_tax(1_275_000 - rules.STANDARD_DEDUCTION) == 0


def test_marginal_relief_never_takes_more_than_the_extra_income():
    for extra in (1, 5_000, 50_000, 70_000):
        tax = engine.income_tax(rules.REBATE_LIMIT + extra)
        assert tax <= round(extra * 1.04)


# --- PF ------------------------------------------------------------------------

def test_pf_capped_at_new_25000_ceiling():
    o = Offer(basic=40_000 * 12, hra=16_000 * 12, special=24_000 * 12)
    # wages: basic 40k; excluded 40k of 80k total = exactly 50% -> no add-back.
    assert engine.pf_wages_monthly(o) == 40_000
    assert engine.employee_pf_annual(o) == 0.12 * 25_000 * 12  # 3,000 a month


def test_pf_on_full_wages_when_not_capped():
    o = Offer(basic=40_000 * 12, hra=16_000 * 12, special=24_000 * 12, pf_capped=False)
    assert engine.employee_pf_annual(o) == 0.12 * 40_000 * 12


def test_fifty_percent_rule_adds_back_excess_allowances():
    # basic 10k of 40k total: allowances 30k > 20k cap -> 10k added back to wages.
    o = Offer(basic=10_000 * 12, hra=4_000 * 12, special=26_000 * 12)
    assert engine.pf_wages_monthly(o) == 20_000


# --- professional tax ------------------------------------------------------------

def test_professional_tax_by_state():
    assert engine.professional_tax_annual("Karnataka", 40_000) == (2_400, True)
    assert engine.professional_tax_annual("karnataka", 20_000) == (0, True)
    assert engine.professional_tax_annual("Maharashtra", 40_000) == (2_500, True)
    assert engine.professional_tax_annual("Delhi", 90_000) == (0, True)
    assert engine.professional_tax_annual("Atlantis", 90_000) == (0, False)


# --- whole offers ------------------------------------------------------------------

def simple_offer(**kw):
    base = dict(ctc=600_000, basic=270_000, hra=108_000, special=162_000,
                gratuity_in_ctc=0, state="Karnataka")
    base.update(kw)
    return Offer(**base)


def test_monthly_inhand_by_hand():
    o = simple_offer()
    r = engine.calculate(o)
    fixed = 540_000
    pf = 0.12 * 22_500 * 12            # basic 22.5k/month, under the ceiling
    pt = 2_400
    tax = 0                            # 5.4L - 75k = 4.65L -> rebate
    assert r["monthly_inhand"] == round((fixed - pf - pt - tax) / 12)
    assert r["annual"]["income_tax"] == 0


def test_inhand_is_less_than_ctc_div_12():
    r = engine.calculate(simple_offer())
    assert r["monthly_inhand"] < r["ctc_div_12"]


def test_ctc_check_detects_missing_money():
    o = simple_offer(ctc=700_000)
    assert engine.calculate(o)["ctc_check"]["adds_up"] is False


def test_ctc_check_passes_when_parts_match():
    # fixed 5.4L + employer PF 32.4k + gratuity 27.6k = 6.0L
    o = simple_offer(gratuity_in_ctc=27_600)
    assert engine.calculate(o)["ctc_check"]["adds_up"] is True


def test_variable_and_joining_bonus_reach_year1_cash_not_monthly():
    plain = engine.calculate(simple_offer())
    extra = engine.calculate(simple_offer(variable=60_000, joining_bonus=50_000, ctc=660_000))
    assert extra["monthly_inhand"] == plain["monthly_inhand"]
    assert extra["year1_cash"] > plain["year1_cash"]


def test_bond_and_clawback_only_before_their_months():
    o = simple_offer(bond_amount=150_000, bond_months=24, joining_bonus=50_000, clawback_months=12)
    rows = {r["month"]: r for r in engine.calculate(o)["exit"]}
    assert rows[6]["exit_cost"] == 200_000
    assert rows[12]["exit_cost"] == 150_000      # clawback over, bond still on
    assert rows[24]["exit_cost"] == 0


def test_only_ctc_given_is_estimated_and_said_so():
    r = engine.calculate(Offer(ctc=500_000, state="Delhi"))
    assert r["annual"]["fixed"] > 0
    assert any("estimated" in n for n in r["notes"])


def test_unknown_state_is_reported():
    r = engine.calculate(simple_offer(state="Atlantis"))
    assert any("Atlantis" in n for n in r["notes"])


def test_stated_employer_pf_is_used():
    from asli_ctc.engine import Offer, calculate
    o = Offer(ctc=504600, basic=240000, hra=96000, special=147000,
              employer_pf_in_ctc=True, employer_pf=21600, state="Tamil Nadu")
    r = calculate(o)
    assert r["ctc_check"]["adds_up"]
    assert r["not_in_pocket"]["employer_pf"] == 21600
    assert r["annual"]["employee_pf"] == 21600
