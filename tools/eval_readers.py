"""Compare the regex reader and the AI reader on tests/letter_set.py.

Run: python tools/eval_readers.py   (needs ADAPTION_API_KEY for the AI column)
Writes tools/eval_readers_result.md.
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from asli_ctc import ai_reader, parse  # noqa: E402
from letter_set import LETTERS  # noqa: E402


def same(got, want):
    if got is None:
        return False
    if isinstance(want, bool):
        return got is want
    if isinstance(want, (int, float)):
        return abs(float(got) - want) <= 1
    return str(got).lower() == str(want).lower()


def main():
    if not ai_reader.api_key():
        sys.exit("No ADAPTION_API_KEY set")
    rows, tot, rx_ok, ai_ok, secs = [], 0, 0, 0, []
    for L in LETTERS:
        rx = parse.parse_text(L["text"])["fields"]
        t0 = time.time()
        res = ai_reader.read_offer(L["text"])
        secs.append(time.time() - t0)
        ai = res["fields"]
        r = sum(same(rx.get(k), v) for k, v in L["expect"].items())
        a = sum(same(ai.get(k), v) for k, v in L["expect"].items())
        n = len(L["expect"])
        tot += n; rx_ok += r; ai_ok += a
        miss_rx = [k for k, v in L["expect"].items() if not same(rx.get(k), v)]
        miss_ai = [k for k, v in L["expect"].items() if not same(ai.get(k), v)]
        rows.append(f"| {L['id']} | {r}/{n} | {a}/{n} | {res['reader']} | {', '.join(miss_rx) or '-'} | {', '.join(miss_ai) or '-'} | {', '.join(res.get('ai_rejected', [])) or '-'} |")
    out = ["# Reader accuracy on 8 made-up messy letters", "",
           f"Model: {ai_reader.DEFAULT_MODEL} on Adaption. Fields scored: {tot}.", "",
           f"- Regex reader: {rx_ok}/{tot} fields correct",
           f"- AI reader (checked, regex fills gaps): {ai_ok}/{tot} fields correct",
           f"- AI time per letter: {min(secs):.1f}-{max(secs):.1f} s", "",
           "| Letter | Regex | AI | Used | Regex missed | AI missed | AI figures rejected |",
           "|---|---|---|---|---|---|---|", *rows]
    text = "\n".join(out) + "\n"
    (ROOT / "tools" / "eval_readers_result.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
