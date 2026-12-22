import urllib.error

from asli_ctc import ai_reader
from asli_ctc.samples import NIMBUS


def _with_key(monkeypatch):
    monkeypatch.setenv("ADAPTION_API_KEY", "test-key")


def test_no_key_uses_regex():
    r = ai_reader.read_offer(NIMBUS, caller=lambda *a: 1 / 0)
    assert r["reader"] == "regex"
    assert r["fields"]["ctc"] == 600000


def test_ai_fields_that_appear_are_kept(monkeypatch):
    _with_key(monkeypatch)
    r = ai_reader.read_offer(NIMBUS, caller=lambda t, k: {"ctc": "6,00,000", "basic": 239845, "role": "Trainee"})
    assert r["reader"] == "ai"
    assert r["fields"]["ctc"] == 600000
    assert r["fields"]["role"] == "Trainee"
    assert "bond_amount" in r["fields"]        # regex fields still fill the gaps


def test_invented_numbers_are_dropped(monkeypatch):
    _with_key(monkeypatch)
    r = ai_reader.read_offer(NIMBUS, caller=lambda t, k: {"ctc": 600000, "basic": 312345})
    assert r["fields"]["basic"] == 239845          # regex value, not the made-up one
    assert "basic" in r["ai_rejected"]


def test_invented_ctc_falls_back(monkeypatch):
    _with_key(monkeypatch)
    r = ai_reader.read_offer(NIMBUS, caller=lambda t, k: {"ctc": 900000})
    assert r["reader"] == "regex"
    assert r["fields"]["ctc"] == 600000


def test_invented_email_dropped(monkeypatch):
    _with_key(monkeypatch)
    r = ai_reader.read_offer(NIMBUS, caller=lambda t, k: {"ctc": 600000, "hr_email": "x@gmail.com"})
    assert r["fields"].get("hr_email") != "x@gmail.com"


def test_service_down_falls_back(monkeypatch):
    _with_key(monkeypatch)

    def boom(t, k):
        raise urllib.error.URLError("down")
    r = ai_reader.read_offer(NIMBUS, caller=boom)
    assert r["reader"] == "regex"
    assert "ai_error" in r


def test_bad_json_falls_back(monkeypatch):
    _with_key(monkeypatch)

    def bad(t, k):
        raise ValueError("not json")
    assert ai_reader.read_offer(NIMBUS, caller=bad)["reader"] == "regex"


def test_per_visitor_limit(monkeypatch):
    _with_key(monkeypatch)
    ai_reader._recent.clear()
    ok = lambda t, k: {"ctc": 600000}
    used = [ai_reader.read_offer(NIMBUS, caller=ok, client="1.2.3.4")["reader"]
            for _ in range(ai_reader.AI_READS_PER_HOUR + 1)]
    assert used[:-1] == ["ai"] * ai_reader.AI_READS_PER_HOUR
    assert used[-1] == "regex"
    assert ai_reader.read_offer(NIMBUS, caller=ok, client="5.6.7.8")["reader"] == "ai"
    ai_reader._recent.clear()
