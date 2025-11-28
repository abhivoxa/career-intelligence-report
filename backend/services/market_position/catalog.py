from typing import Dict, Any, Optional

# --- Education tiers ---

EDUCATION_TIERS: Dict[str, Dict[str, list[str]]] = {
    "india": {
        "tier1": [
            "Indian Institute of Management Ahmedabad",
            "IIM Ahmedabad",
            "Indian Institute of Management Bangalore",
            "IIM Bangalore",
            "Indian Institute of Management Calcutta",
            "IIM Calcutta",
            "Indian School of Business",
            "ISB Hyderabad",
            "Indian Institute of Technology Bombay",
            "IIT Bombay",
            "Indian Institute of Technology Delhi",
            "IIT Delhi",
            "Indian Institute of Technology Madras",
            "IIT Madras",
            "Indian Institute of Technology Kanpur",
            "IIT Kanpur",
            "Indian Institute of Technology Kharagpur",
            "IIT Kharagpur",
        ],
        "tier2": [
            "NIT Trichy",
            "National Institute of Technology Trichy",
            "BITS Pilani",
            "Birla Institute of Technology and Science, Pilani",
            "XLRI Jamshedpur",
            "SPJIMR Mumbai",
            "SP Jain Institute of Management and Research",
            "FMS Delhi",
            "Faculty of Management Studies, University of Delhi",
            "MDI Gurgaon",
            "Management Development Institute Gurgaon",
            "IIFT Delhi",
            "Indian Institute of Foreign Trade",
        ],
        "tier3": [
            "Symbiosis Institute of Business Management",
            "SIBM Pune",
            "NMIMS Mumbai",
            "Narsee Monjee Institute of Management Studies",
            "Pune University",
            "University of Mumbai",
            "Delhi University",
        ],
    },
    "us": {
        "tier1": [
            "Harvard University",
            "Stanford University",
            "Massachusetts Institute of Technology",
            "MIT",
            "Yale University",
            "Princeton University",
            "Columbia University",
            "University of Pennsylvania",
            "Wharton School",
            "University of Chicago",
            "Booth School of Business",
        ],
        "tier2": [
            "UC Berkeley",
            "University of California, Berkeley",
            "UCLA",
            "University of California, Los Angeles",
            "University of Michigan",
            "Ross School of Business",
            "NYU",
            "New York University",
            "Stern School of Business",
        ],
        "tier3": [
            "Boston University",
            "Northeastern University",
            "Arizona State University",
            "ASU",
            "UIUC",
            "University of Illinois at Urbana-Champaign",
        ],
    },
    "global": {
        "tier1": [
            "London Business School",
            "LBS",
            "INSEAD",
            "HEC Paris",
            "Saïd Business School",
            "University of Oxford",
            "Judge Business School",
            "University of Cambridge",
            "NUS",
            "National University of Singapore",
            "HKUST",
            "Hong Kong University of Science and Technology",
        ],
        "tier2": [
            "Imperial College London",
            "Warwick Business School",
            "Esade Business School",
            "IE Business School",
            "Rotterdam School of Management",
            "University of British Columbia",
            "UBC",
        ],
        "tier3": [
            "Standard public university",
            "Regional university",
            "Private college",
        ],
    },
}

# --- Company tiers ---

COMPANY_TIERS: Dict[str, Dict[str, list[str]]] = {
    "india": {
        "tier1": [
            "Google",
            "Google India",
            "Alphabet",
            "Microsoft",
            "Amazon",
            "Meta",
            "Facebook",
            "Apple",
            "McKinsey & Company",
            "Boston Consulting Group",
            "BCG",
            "Bain & Company",
            "Goldman Sachs",
            "Morgan Stanley",
            "J.P. Morgan",
            "JP Morgan",
            "Reliance Industries",
            "Hindustan Unilever",
            "HUL",
            "Tata Consultancy Services",
            "TCS",
            "Infosys",
            "Wipro",
            "HDFC Bank",
            "ICICI Bank",
        ],
        "tier2": [
            "Accenture",
            "Capgemini",
            "Deloitte",
            "PwC",
            "PricewaterhouseCoopers",
            "EY",
            "KPMG",
            "Tech Mahindra",
            "HCL Technologies",
            "Larsen & Toubro",
            "L&T",
            "Cognizant",
            "Genpact",
            "Zoho",
            "Freshworks",
            "Flipkart",
            "Swiggy",
            "Zomato",
        ],
        "tier3": [
            "Regional manufacturing company",
            "Regional IT services firm",
            "Family-owned business group",
            "Local consulting firm",
        ],
        "startup": [
            "Seed stage startup",
            "Series A startup",
            "Early-stage SaaS startup",
            "Stealth startup",
        ],
    },
    "us": {
        "tier1": [
            "Google",
            "Alphabet",
            "Meta",
            "Facebook",
            "Apple",
            "Amazon",
            "Microsoft",
            "Netflix",
            "NVIDIA",
            "Tesla",
            "McKinsey & Company",
            "Boston Consulting Group",
            "BCG",
            "Bain & Company",
            "Goldman Sachs",
            "Morgan Stanley",
            "J.P. Morgan",
            "JP Morgan",
            "BlackRock",
        ],
        "tier2": [
            "Deloitte",
            "PwC",
            "EY",
            "KPMG",
            "Salesforce",
            "Adobe",
            "Oracle",
            "IBM",
            "SAP",
            "ServiceNow",
            "Stripe",
            "Airbnb",
            "Uber",
            "Lyft",
            "Snowflake",
            "Palantir",
            "Workday",
        ],
        "tier3": [
            "Mid-sized SaaS company",
            "Mid-sized consulting firm",
            "Regional bank",
            "Regional insurance company",
        ],
        "startup": [
            "YC startup",
            "Seed stage startup",
            "Series A startup",
            "Series B startup",
        ],
    },
    "global": {
        "tier1": [
            "Samsung",
            "Tencent",
            "Alibaba",
            "ByteDance",
            "TikTok",
            "Sony",
            "Siemens",
            "Nestlé",
            "Unilever",
            "Roche",
            "Novartis",
            "HSBC",
            "UBS",
        ],
        "tier2": [
            "Regional telecom operator",
            "Regional energy company",
            "Strong regional bank",
        ],
        "tier3": [
            "Local SME",
            "Local services firm",
            "Local trading company",
        ],
        "startup": [
            "Startup",
            "Scale-up",
        ],
    },
}


def classify_education_tier(institution: str | None, locale: str = "india") -> Optional[str]:
    if not institution:
        return None
    name = institution.strip().lower()
    catalog = EDUCATION_TIERS.get(locale, {})
    for tier_label, schools in catalog.items():
        for s in schools:
            if s.lower() in name:
                return tier_label
    return "tier3"


def classify_company_tier(company: str | None, locale: str = "india") -> Optional[str]:
    if not company:
        return None
    name = company.strip().lower()
    catalog = COMPANY_TIERS.get(locale, {})

    for s in catalog.get("startup", []):
        if s.lower() in name:
            return "startup"

    for tier_label in ["tier1", "tier2", "tier3"]:
        for c in catalog.get(tier_label, []):
            if c.lower() in name:
                return tier_label

    return "tier3"
