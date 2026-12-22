# Reader accuracy on 8 made-up messy letters

Model: gemma-4-26b-a4b-it on Adaption. Fields scored: 56.

- Regex reader: 39/56 fields correct
- AI reader (checked, regex fills gaps): 56/56 fields correct
- AI time per letter: 1.9-2.7 s

| Letter | Regex | AI | Used | Regex missed | AI missed | AI figures rejected |
|---|---|---|---|---|---|---|
| lpa_lakhs | 5/7 | 7/7 | ai | ctc, employer_pf | - | - |
| monthly_only | 4/8 | 8/8 | ai | basic, hra, special, employer_pf | - | - |
| monthly_annual_columns | 2/7 | 7/7 | ai | ctc, basic, hra, special, employer_pf | - | - |
| prose_bond | 4/5 | 5/5 | ai | variable | - | basic |
| fake_lpa | 3/4 | 4/4 | ai | ctc | - | - |
| signon_one_year | 7/9 | 9/9 | ai | joining_bonus, clawback_months | - | - |
| bond_in_words | 5/7 | 7/7 | ai | bond_amount, bond_months | - | - |
| fixed_and_total | 9/9 | 9/9 | ai | - | - | - |
