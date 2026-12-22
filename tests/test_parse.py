from asli_ctc import engine, flags, parse
from asli_ctc.engine import Offer
from asli_ctc.samples import SAMPLES


def fields(name):
    return parse.parse_text(SAMPLES[name]["text"])["fields"]


def test_nimbus_breakup_is_read():
    f = fields("nimbus")
    assert f["ctc"] == 600_000
    assert f["basic"] == 239_845
    assert f["hra"] == 95_938
    assert f["special"] == 143_907
    assert f["variable"] == 30_000
    assert f["joining_bonus"] == 50_000
    assert f["joining_bonus_in_ctc"] is True
    assert f["clawback_months"] == 12
    assert f["gratuity_in_ctc"] == 11_529
    assert f["bond_amount"] == 150_000 and f["bond_months"] == 24
    assert f["employer_pf_in_ctc"] is True
    assert f["state"] == "Karnataka"
    assert f["hr_email"] == "talent@nimbuscloudworks.in"
    assert f["interview_held"] is True


def test_kaveri_has_no_bond_and_reads_insurance():
    f = fields("kaveri")
    assert f["ctc"] == 480_000
    assert f["insurance"] == 6_000
    assert "bond_amount" not in f
    assert f["state"] == "Maharashtra"


def test_globalsoft_fake_signals_are_read():
    f = fields("globalsoft")
    assert f["ctc"] == 720_000
    assert f["fee_asked"] == 4_999
    assert f["hr_email"].endswith("@gmail.com")
    assert f["interview_held"] is False


def test_sample_breakups_add_up():
    for name in ("nimbus", "kaveri"):
        o = Offer.from_dict(fields(name))
        assert engine.calculate(o)["ctc_check"]["adds_up"], name


def test_fake_sample_gets_three_red_flags():
    o = Offer.from_dict(fields("globalsoft"))
    reds = [f for f in flags.check(o, engine.calculate(o)) if f["level"] == "red"]
    assert {f["rule"] for f in reds} == {"fee", "free_email", "no_interview"}


def test_lpa_amounts():
    f = parse.parse_text("Your CTC is 6.5 LPA.")["fields"]
    assert f["ctc"] == 650_000


def test_numbers_check_catches_invented_values():
    text = SAMPLES["kaveri"]["text"]
    good = {"ctc": 480_000, "basic": 223_585}
    bad = {"ctc": 480_000, "basic": 250_000}
    assert parse.numbers_appear(good, text) == []
    assert parse.numbers_appear(bad, text) == ["basic"]
