from asli_ctc import engine, explain, flags, parse
from asli_ctc.engine import Offer
from asli_ctc.samples import SAMPLES


def analysed(name):
    o = Offer.from_dict(parse.parse_text(SAMPLES[name]["text"])["fields"])
    r = engine.calculate(o)
    fl = flags.check(Offer.from_dict(r["offer"]), r)
    return r, fl, explain.explain(r, fl)


def test_indian_digit_grouping():
    assert explain.rs(150000) == "Rs 1,50,000"
    assert explain.rs(37376) == "Rs 37,376"
    assert explain.rs(999) == "Rs 999"
    assert explain.rs(12345678) == "Rs 1,23,45,678"


def test_bond_alone_does_not_trigger_fake_warning():
    _, _, lines = analysed("nimbus")
    assert not any("fake" in l for l in lines)


def test_fake_offer_warning_comes_first():
    _, _, lines = analysed("globalsoft")
    assert "fake" in lines[0] and "1930" in lines[0]


def test_ai_text_check_accepts_engine_numbers_only():
    r, _, _ = analysed("kaveri")
    good = f"Har mahine Rs {r['monthly_inhand']:,} aayenge."
    bad = "Har mahine Rs 45,000 aayenge."
    assert explain.check_ai_text(good, r)
    assert not explain.check_ai_text(bad, r)
