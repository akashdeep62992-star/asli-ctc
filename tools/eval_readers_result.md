# Reader accuracy on 8 made-up messy letters

Model: gemma-4-26b-a4b-it on Adaption. Fields scored: 51.

- Regex reader: 37/51 fields correct
- AI reader (checked, regex fills gaps): 51/51 fields correct
- AI time per letter: 1.8-2.4 s

| Letter | Regex | AI | Used | Regex missed | AI missed | AI figures rejected |
|---|---|---|---|---|---|---|
| lpa_lakhs | 5/6 | 6/6 | ai | ctc | - | - |
| monthly_only | 4/7 | 7/7 | ai | basic, hra, special | - | - |
| monthly_annual_columns | 2/6 | 6/6 | ai | ctc, basic, hra, special | - | - |
| prose_bond | 4/5 | 5/5 | ai | variable | - | basic |
| fake_lpa | 3/4 | 4/4 | ai | ctc | - | - |
| signon_one_year | 6/8 | 8/8 | ai | joining_bonus, clawback_months | - | - |
| bond_in_words | 5/7 | 7/7 | ai | bond_amount, bond_months | - | - |
| fixed_and_total | 8/8 | 8/8 | ai | - | - | - |
