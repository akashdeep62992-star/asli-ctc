"""Eight made-up offer letters in messier formats, with the answer a careful human
would read from each. Used by tools/eval_readers.py to compare the regex and AI
readers. Companies and people are invented.
"""

LETTERS = [
    {
        "id": "lpa_lakhs",
        "text": """ORBITAL DATA LABS PVT LTD
Dear Ritika, we are happy to offer you the role of Data Analyst at our Bengaluru office.
Your package is 5.4 LPA, split as below.
Basic: 2.16 L
HRA: 1.08 L
Special allowance: 1.8 L
Employer contribution to PF: 0.36 L
Please confirm by email to people@orbitaldatalabs.com.""",
        "expect": {"ctc": 540000, "basic": 216000, "hra": 108000, "special": 180000,
                   "state": "Karnataka", "employer_pf_in_ctc": True, "employer_pf": 36000},
    },
    {
        "id": "monthly_only",
        "text": """Hyderabad, 2 December 2026
Offer of employment - Trainee Engineer
Your annual CTC will be Rs. 4,20,000 p.a. The monthly components are:
Basic Salary  Rs. 15,000 per month
House Rent Allowance  Rs. 7,500 per month
Special Allowance  Rs. 9,000 per month
Employer PF  Rs. 1,800 per month
In addition, a variable pay of Rs. 20,400 per year is paid on performance.
Regards, HR, Tessellate Systems (hr@tessellate.co.in)""",
        "expect": {"ctc": 420000, "basic": 180000, "hra": 90000, "special": 108000,
                   "variable": 20400, "state": "Telangana", "employer_pf_in_ctc": True, "employer_pf": 21600},
    },
    {
        "id": "monthly_annual_columns",
        "text": """MARINA SOFTWARE PRIVATE LIMITED
Chennai
Annexure A - Compensation (in Rs)
Component | Monthly | Annual
Basic | 20,000 | 2,40,000
HRA | 8,000 | 96,000
Special Allowance | 12,250 | 1,47,000
Employer PF | 1,800 | 21,600
Total CTC | 42,050 | 5,04,600
Contact: careers@marinasoftware.in""",
        "expect": {"ctc": 504600, "basic": 240000, "hra": 96000, "special": 147000,
                   "state": "Tamil Nadu", "employer_pf_in_ctc": True, "employer_pf": 21600},
    },
    {
        "id": "prose_bond",
        "text": """Dear Kabir,
Further to your interview, we are pleased to appoint you as Associate Consultant in our Pune office.
Your annual fixed compensation will be INR 6,50,000, of which basic pay is 50%.
In addition, you will be eligible for a performance-linked incentive of up to INR 50,000 a year,
making your total cost to company INR 7,00,000.
If you resign within 18 months of joining, you shall reimburse the training cost of INR 1,00,000.
Yours, Talent Team, Quillon Advisory (talent@quillon.co)""",
        "expect": {"ctc": 700000, "variable": 50000, "bond_amount": 100000, "bond_months": 18,
                   "state": "Maharashtra"},
    },
    {
        "id": "fake_lpa",
        "text": """Congratulations!! You have been SELECTED for the post of Java Developer at Zentrix Global Services.
You were selected based on your resume only, there is no interview round.
Salary package: 8.5 LPA. Work location: Noida.
To receive your joining kit, pay a one-time registration fee of Rs 2,500 by UPI today.
Contact: zentrix.hiring2026@yahoo.com""",
        "expect": {"ctc": 850000, "fee_asked": 2500, "interview_held": False,
                   "state": "Uttar Pradesh"},
    },
    {
        "id": "signon_one_year",
        "text": """FERNHILL ANALYTICS LIMITED
Gurugram
We are delighted to offer you the position of Business Analyst.
Total CTC: Rs. 9,00,000 per annum.
Basic: Rs. 3,60,000. HRA: Rs. 1,80,000. Special Allowance: Rs. 3,16,800. Employer PF: Rs. 43,200.
You will also receive a one-time sign-on amount of Rs. 75,000, paid with your first salary.
This sign-on amount is outside the CTC and is recoverable in full if you leave before completing one year.
hr@fernhill.in""",
        "expect": {"ctc": 900000, "basic": 360000, "hra": 180000, "special": 316800,
                   "joining_bonus": 75000, "clawback_months": 12, "state": "Haryana",
                   "employer_pf_in_ctc": True, "employer_pf": 43200},
    },
    {
        "id": "bond_in_words",
        "text": """VARDHAN TECH SOLUTIONS PVT. LTD.
Ahmedabad
Designation: Graduate Engineer Trainee
Cost to Company: Rs. 3,60,000 per annum (Basic Rs. 1,80,000; HRA Rs. 72,000; Special Allowance Rs. 1,08,000).
You will sign a service agreement for a period of two years from the date of joining.
If you leave before two years, you will pay liquidated damages of Rs. 2,00,000 to the company.
hr@vardhantech.com""",
        "expect": {"ctc": 360000, "basic": 180000, "hra": 72000, "special": 108000,
                   "bond_amount": 200000, "bond_months": 24, "state": "Gujarat"},
    },
    {
        "id": "fixed_and_total",
        "text": """SALT LAKE DIGITAL PRIVATE LIMITED
Sector V, Kolkata
Salary structure (annual)
Fixed CTC: Rs. 5,00,000
Variable Pay (target): Rs. 40,000
Total CTC: Rs. 5,40,000
Of the fixed CTC: Basic Rs. 2,00,000, HRA Rs. 80,000, Employer PF Rs. 21,600,
Gratuity (as per Payment of Gratuity Act) Rs. 9,615, Special Allowance Rs. 1,88,785.
people@saltlakedigital.in""",
        "expect": {"ctc": 540000, "basic": 200000, "hra": 80000, "special": 188785,
                   "variable": 40000, "gratuity_in_ctc": 9615, "state": "West Bengal",
                   "employer_pf_in_ctc": True, "employer_pf": 21600},
    },
]
