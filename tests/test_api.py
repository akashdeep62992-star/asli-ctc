from pathlib import Path

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)
SAMPLES = Path(__file__).resolve().parents[1] / "static" / "samples"


def test_home_page_loads():
    r = client.get("/")
    assert r.status_code == 200 and "Asli CTC" in r.text


def test_samples_and_analyse():
    samples = client.get("/api/samples").json()
    offers = [s["fields"] for s in samples[:2]]
    data = client.post("/api/analyse", json={"offers": offers}).json()
    assert len(data["results"]) == 2
    for res in data["results"]:
        assert 0 < res["monthly_inhand"] < res["ctc_div_12"]
        assert res["ctc_check"]["adds_up"]


def test_pdf_upload_reads_the_same_numbers_as_text():
    pdf = (SAMPLES / "nimbus-offer.pdf").read_bytes()
    r = client.post("/api/parse-pdf", files={"file": ("nimbus.pdf", pdf, "application/pdf")})
    assert r.status_code == 200
    f = r.json()["fields"]
    assert f["ctc"] == 600_000 and f["bond_amount"] == 150_000 and f["basic"] == 239_845


def test_bad_pdf_is_rejected_cleanly():
    r = client.post("/api/parse-pdf", files={"file": ("x.pdf", b"not a pdf", "application/pdf")})
    assert r.status_code == 400


def test_too_many_offers_rejected():
    r = client.post("/api/analyse", json={"offers": [{}] * 4})
    assert r.status_code == 400


def test_huge_text_rejected():
    r = client.post("/api/parse-text", json={"text": "a" * 60_000})
    assert r.status_code == 413
