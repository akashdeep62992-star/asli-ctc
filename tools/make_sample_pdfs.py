"""Write the sample offer letters as PDFs into static/samples/ (for the upload demo)."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from asli_ctc.samples import SAMPLES

out = Path(__file__).resolve().parents[1] / "static" / "samples"
out.mkdir(parents=True, exist_ok=True)

for key, s in SAMPLES.items():
    path = out / f"{key}-offer.pdf"
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    y = h - 60
    for i, line in enumerate(s["text"].splitlines()):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 13 if i == 0 else 10.5)
        c.drawString(56, y, line)
        y -= 18 if i == 0 else 15
    c.save()
    print(path)
