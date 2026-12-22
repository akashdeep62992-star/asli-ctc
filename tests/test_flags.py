from asli_ctc import engine, flags
from asli_ctc.engine import Offer


def run(**kw):
    base = dict(ctc=600_000, basic=270_000, hra=108_000, special=162_000, state="Karnataka")
    base.update(kw)
    o = Offer(**base)
    r = engine.calculate(o)
    return {f["rule"]: f for f in flags.check(o, r)}


def test_clean_offer_has_no_red_flags():
    found = run(hr_email="hr@nimbus.co.in")
    assert not [f for f in found.values() if f["level"] == "red"]


def test_fee_is_red():
    assert run(fee_asked=4_999)["fee"]["level"] == "red"


def test_free_email_is_red():
    assert run(hr_email="careers.globalsoft@gmail.com")["free_email"]["level"] == "red"


def test_company_email_is_fine():
    assert "free_email" not in run(hr_email="talent@infra-sys.com")


def test_no_interview_is_red():
    assert run(interview_held=False)["no_interview"]["level"] == "red"


def test_big_bond_is_red_small_bond_amber():
    assert run(bond_amount=150_000, bond_months=24)["bond"]["level"] == "red"
    assert run(bond_amount=20_000, bond_months=12)["bond"]["level"] == "amber"


def test_high_variable_share_is_flagged():
    assert "variable" in run(variable=120_000, ctc=720_000)
    assert "variable" not in run(variable=30_000, ctc=630_000)


def test_every_red_flag_has_a_source():
    found = run(fee_asked=1, hr_email="x@gmail.com", interview_held=False, bond_amount=200_000, bond_months=24)
    for f in found.values():
        if f["level"] == "red":
            assert f["source"].startswith("https://")
