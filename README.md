# Asli CTC

**CTC / 12 is not your salary.** Upload a campus offer letter and see what actually reaches your bank account each month, what leaving early would cost you, and whether the offer looks fake. You can put two offers side by side.

Built by team **Code Tripod** for BuildSetu 2026 (Gyan Setu).

**Try it live: https://asli-ctc.onrender.com** (free hosting: the first visit after a quiet spell takes up to a minute to wake up).

![Two offers compared](docs/compare.png)

## Why

A final-year student often has to pick between two offers in one evening. The letters quote CTC, and CTC includes money that never reaches a monthly account: the company's PF share, gratuity (paid only after 5 years), variable pay and one-time bonuses. Bonds and joining-bonus paybacks are usually tucked into an annexure. Fake offers that ask for a "refundable deposit" target exactly these students.

On our two sample letters, the one with Rs 1,20,000 more CTC pays only Rs 2,556 more a month in hand. It also carries a Rs 1.5 lakh bond.

## What it does

- **Reads the letter.** You upload a PDF or paste the text. An AI model on Adaption's API reads the fields. Every rupee figure it returns must appear in the letter; any figure that doesn't is dropped. If the AI is unavailable, a built-in regex reader is used. You can correct any field yourself.
- **Real monthly in-hand.** It applies income tax (new regime, FY 2026-27, with the Rs 75,000 standard deduction and the rebate up to Rs 12 lakh), your PF (wage ceiling Rs 25,000 from 17 Sep 2026, with the Code on Wages 50% rule) and professional tax by state.
- **Where the CTC goes.** One bar shows the split: your account, tax, PF, gratuity and variable pay.
- **Leaving early.** A slider shows the most you may owe (bond plus joining-bonus payback) for any month from 1 to 36.
- **Fake-offer flags.** It checks for a fee or deposit being asked, an HR email on Gmail or Yahoo, and an offer made without an interview. These rules come from MHA/I4C and AICTE advisories. A fake offer never wins the comparison.
- **Hinglish summary** of each offer.

![Fake offer warning](docs/fake.png)

## Design: code decides, AI only reads

```
offer letter -> text (pypdf) -> AI reader (Adaption) -> check: every figure is in the letter -> editable form
                                       \-> regex reader if the AI fails or a check fails
editable form -> in-hand engine (plain Python, tested) + red-flag rules -> compare view
```

Money maths has to be right every time, so the model never computes anything. Every tax, PF and professional-tax number lives in [`asli_ctc/rules.py`](asli_ctc/rules.py), each with its source link.

### Reader accuracy

We wrote 8 messy, made-up letters ([`tests/letter_set.py`](tests/letter_set.py)): LPA figures, monthly-only tables, monthly plus annual columns, bonds written in words, and a fake offer. We then scored both readers against the answers by hand ([`tools/eval_readers_result.md`](tools/eval_readers_result.md)):

| Reader | Fields correct |
|---|---|
| Regex only | 39 / 56 |
| AI (gemma-4-26b-a4b-it on Adaption), checked | 56 / 56 |

This is a small test set written by us. The next step is to test real, anonymised letters.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env            # then put your Adaption key in .env (optional)
uvicorn app:app --port 8931
pytest -q                         # 55 tests
```

Without a key, the app runs with the regex reader. Each visitor gets 20 AI reads an hour.

## Limits

This gives an estimate, not tax or legal advice. The old tax regime, scanned (image-only) PDFs, and professional tax outside nine states are not covered yet. The sample companies and letters are made up.

## Team

- **Akashdeep** (lead): idea, research, engine, web app, deck
- **Aryan Raj**: deck and idea review
- **Arka Prabha**: prototype testing and bug reports

## AI use

The app uses Adaption's model to read letters, never for maths. An AI coding assistant helped us with research and code. We chose the idea and scope, and we review and test what goes in.
