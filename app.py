"""Asli CTC web app."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from asli_ctc import ai_reader, engine, explain, flags, parse
from asli_ctc.engine import Offer
from asli_ctc.samples import SAMPLES

ROOT = Path(__file__).parent
MAX_UPLOAD = 2 * 1024 * 1024   # 2 MB is plenty for an offer letter
MAX_TEXT = 50_000

app = FastAPI(title="Asli CTC")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


def analyse(fields: dict) -> dict:
    o = Offer.from_dict(fields)
    result = engine.calculate(o)
    fl = flags.check(Offer.from_dict(result["offer"]), result)
    result["flags"] = fl
    result["explain"] = explain.explain(result, fl)
    return result


def client_id(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "unknown")


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/samples")
def samples():
    out = []
    for key, s in SAMPLES.items():
        parsed = parse.parse_text(s["text"])
        out.append({"key": key, "title": s["title"], "text": s["text"], "fields": parsed["fields"]})
    return out


class TextIn(BaseModel):
    text: str


@app.post("/api/parse-text")
def parse_text(body: TextIn, request: Request):
    if len(body.text) > MAX_TEXT:
        raise HTTPException(413, "Text too long")
    return ai_reader.read_offer(body.text, client=client_id(request))


@app.post("/api/parse-pdf")
async def parse_pdf(request: Request, file: UploadFile = File(...)):
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "PDF too large (max 2 MB)")
    try:
        text = parse.pdf_to_text(data)
    except Exception:
        raise HTTPException(400, "Could not read this PDF. Try pasting the text instead.")
    if not text.strip():
        raise HTTPException(400, "This PDF has no text layer (it may be a scan). Paste the text instead.")
    result = ai_reader.read_offer(text[:MAX_TEXT], client=client_id(request))
    result["text"] = text[:MAX_TEXT]
    return result


class CompareIn(BaseModel):
    offers: list[dict]


@app.post("/api/analyse")
def analyse_offers(body: CompareIn):
    if not 1 <= len(body.offers) <= 3:
        raise HTTPException(400, "Send 1 to 3 offers")
    results = [analyse(f) for f in body.offers]
    return {"results": results, "compare": explain.compare(results)}


@app.get("/api/health")
def health():
    return {"ok": True, "ai_reader": bool(ai_reader.api_key())}
