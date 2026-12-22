"""Tax, PF and professional-tax rules for FY 2026-27, in one place.

Every value here has a source. If a rule changes, change it here and the
tests will show what moved.
"""

FY = "2026-27"

# Income-tax Act 2025, new regime (s.202). Budget 2026 kept the slabs.
# https://www.businesstoday.in/personal-finance/tax/story/tax-slabs-fy-2026-27-what-budget-2026-changed-for-individual-taxpayers-and-which-regime-works-best-514044-2026-02-01
TAX_SLABS = [
    (400_000, 0.00),
    (800_000, 0.05),
    (1_200_000, 0.10),
    (1_600_000, 0.15),
    (2_000_000, 0.20),
    (2_400_000, 0.25),
    (float("inf"), 0.30),
]
STANDARD_DEDUCTION = 75_000  # s.19 (was 16(ia))
REBATE_LIMIT = 1_200_000     # s.156 (was 87A): no tax up to this total income
REBATE_MAX = 60_000
CESS = 0.04                  # health and education cess
SURCHARGE_FROM = 5_000_000   # above this the tool does not model surcharge

# EPF wage ceiling raised to Rs 25,000 a month from 17 Sep 2026 (S.O. 5109(E)).
# https://newsonair.gov.in/govt-raises-epf-wage-ceiling-from-rs-15000-to-rs-25000-per-month/
PF_RATE = 0.12
PF_WAGE_CEILING = 25_000

# Code on Wages s.2(y): excluded allowances above half of total pay count as wages.
# https://www.taxmann.com/post/blog/definition-of-wages-section-2y-code-on-wages-50-percent-rule/
WAGES_EXCLUSION_CAP = 0.50

# Gratuity: 15/26 x monthly basic x years, after 5 years (permanent staff).
GRATUITY_RATE_OF_BASIC = 15 / 26 / 12  # about 4.81% of annual basic
GRATUITY_YEARS = 5

# Professional tax, annual, for a fresher's pay level (secondary sources, see facts.md).
# Each entry: (monthly gross above which it applies, annual amount).
PROFESSIONAL_TAX = {
    "karnataka": (25_000, 2_400),
    "maharashtra": (10_000, 2_500),
    "telangana": (20_000, 2_400),
    "west bengal": (40_000, 2_400),
    "gujarat": (12_000, 2_400),
    "tamil nadu": (21_000, 2_500),
    "delhi": (0, 0),
    "haryana": (0, 0),
    "uttar pradesh": (0, 0),
}

FREE_EMAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "yahoo.co.in", "outlook.com", "hotmail.com",
    "rediffmail.com", "protonmail.com", "proton.me", "icloud.com", "aol.com",
}

SOURCES = {
    "tax": "https://www.businesstoday.in/personal-finance/tax/story/tax-slabs-fy-2026-27-what-budget-2026-changed-for-individual-taxpayers-and-which-regime-works-best-514044-2026-02-01",
    "pf": "https://newsonair.gov.in/govt-raises-epf-wage-ceiling-from-rs-15000-to-rs-25000-per-month/",
    "wages50": "https://www.taxmann.com/post/blog/definition-of-wages-section-2y-code-on-wages-50-percent-rule/",
    "gratuity": "https://labour.gov.in/sites/default/files/faqs_on_labour_codes.pdf",
    "pt": "https://razorpay.com/learn/professional-tax/",
    "bond_sc": "https://www.livelaw.in/supreme-court/2025-livelaw-sc-565-vijaya-bank-anr-vs-prashant-b-narnaware-292284",
    "bond_74": "https://recordoflaw.in/sicpa-india-ltd-v-shri-manas-pratim-deb/",
    "scam_mha": "https://sancharsaathi.gov.in/SancharSaathiDocuments/KeepYourselfAwareDocuments/FakeJobCalls.pdf",
    "scam_aicte": "https://news.careers360.com/aicte-warns-stakeholders-against-fake-recruitment-offers",
}
