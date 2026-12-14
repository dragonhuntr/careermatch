"""Shared text cleaning, PII stripping, PDF parsing, and O(N) skill extraction."""

from __future__ import annotations

import html
import io
import re
from functools import lru_cache

from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from pypdf import PdfReader

# Curated multi-domain skills across all 24 resume categories & LinkedIn postings.
# Maps canonical display name -> list of exact lowercased 1-, 2-, or 3-word phrases.
SKILL_PHRASES: dict[str, list[str]] = {
    # Programming & Software
    "Python": ["python"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript"],
    "C++": ["c++"],
    "C#": ["c#"],
    "SQL": ["sql", "mysql", "postgresql", "postgres", "tsql", "pl/sql"],
    "NoSQL": ["nosql", "mongodb", "dynamodb", "redis"],
    "HTML/CSS": ["html", "html5", "css", "css3"],
    "React": ["react", "react.js", "reactjs"],
    "Angular": ["angular", "angular.js", "angularjs"],
    "Node.js": ["node.js", "nodejs"],
    "Flask": ["flask"],
    "Django": ["django"],
    "Spring Boot": ["spring boot", "spring framework"],
    ".NET": [".net", "asp.net"],
    "REST APIs": ["rest api", "rest apis", "restful api", "restful apis", "api integration"],
    "Git": ["git", "github", "gitlab"],
    "Linux": ["linux", "unix", "bash"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"],
    "GCP": ["gcp", "google cloud"],
    "CI/CD": ["ci/cd", "jenkins", "github actions"],
    "Agile / Scrum": ["agile", "scrum", "jira"],
    "Cybersecurity": ["cybersecurity", "information security", "network security", "firewall"],
    "Networking": ["tcp/ip", "cisco", "networking", "vpn", "dns"],
    "IT Support": ["help desk", "helpdesk", "troubleshooting", "active directory", "windows server"],
    "QA Testing": ["selenium", "unit testing", "qa testing", "test automation"],
    # Data & Machine Learning
    "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning", "neural network", "neural networks"],
    "NLP": ["nlp", "natural language processing"],
    "Data Analysis": ["data analysis", "data analytics"],
    "Statistics": ["statistics", "statistical analysis", "hypothesis testing"],
    "Pandas / NumPy": ["pandas", "numpy"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "PyTorch": ["pytorch"],
    "TensorFlow": ["tensorflow", "keras"],
    "Tableau": ["tableau"],
    "Power BI": ["power bi", "powerbi"],
    "Spark / Big Data": ["apache spark", "pyspark", "hadoop", "big data"],
    "ETL / Data Pipelines": ["etl", "data pipeline", "data warehouse", "data warehousing", "snowflake"],
    "R": ["r programming", "rstudio"],
    # Finance & Accounting
    "Financial Analysis": ["financial analysis", "financial modeling"],
    "Accounting": ["accounting", "general ledger", "accounts payable", "accounts receivable"],
    "GAAP": ["gaap"],
    "Auditing": ["audit", "auditing", "internal controls"],
    "Tax Preparation": ["tax preparation", "tax compliance", "tax returns", "tax filing"],
    "Budgeting & Forecasting": ["budgeting", "forecasting", "fp&a", "variance analysis"],
    "QuickBooks": ["quickbooks"],
    "SAP": ["sap"],
    "CPA": ["cpa"],
    "Risk Management": ["risk management", "credit risk", "underwriting"],
    "Banking & Lending": ["commercial banking", "loan processing", "loan origination", "mortgage"],
    "Payroll": ["payroll"],
    # Business, Sales & Marketing
    "Excel": ["excel", "pivot tables", "vlookup"],
    "Microsoft Office": ["microsoft office", "ms office", "powerpoint"],
    "Salesforce / CRM": ["salesforce", "crm", "hubspot"],
    "Project Management": ["project management", "pmp", "ms project"],
    "Business Development": ["business development", "lead generation", "b2b"],
    "Account Management": ["account management", "client relations", "client relationships"],
    "Sales & Negotiation": ["cold calling", "negotiation", "sales strategy", "sales pipeline"],
    "Digital Marketing": ["digital marketing", "email marketing", "content marketing"],
    "SEO / SEM": ["seo", "sem", "google ads", "google analytics"],
    "Social Media": ["social media", "instagram", "tiktok", "facebook ads"],
    "Public Relations": ["public relations", "press release", "press releases", "media relations"],
    "Copywriting": ["copywriting", "content creation", "editorial"],
    "Strategic Planning": ["strategic planning", "market research", "kpi", "kpis"],
    "Customer Service": ["customer service", "customer support", "call center"],
    "Supply Chain & Logistics": ["supply chain", "logistics", "inventory management", "procurement"],
    # HR & People Ops
    "Recruiting": ["recruiting", "recruitment", "talent acquisition", "sourcing"],
    "Onboarding & Training": ["onboarding", "employee training"],
    "HRIS / Workday": ["hris", "workday", "adp", "peoplesoft"],
    "Employee Relations": ["employee relations", "benefits administration", "compensation"],
    "Compliance / Labor Law": ["hr compliance", "labor law", "fmla", "eeo"],
    # Engineering & Construction
    "AutoCAD / CAD": ["autocad", "cad", "solidworks", "revit"],
    "MATLAB": ["matlab"],
    "Mechanical Engineering": ["mechanical engineering", "hvac", "thermodynamics"],
    "Electrical Engineering": ["electrical engineering", "plc", "circuit design", "embedded"],
    "Civil / Structural": ["civil engineering", "structural engineering", "blueprint"],
    "Construction Management": ["construction management", "estimating", "subcontractors"],
    "OSHA / Safety": ["osha", "safety compliance", "quality control"],
    "Lean / Six Sigma": ["six sigma", "lean manufacturing", "continuous improvement"],
    # Healthcare
    "Patient Care": ["patient care", "clinical", "bedside"],
    "EHR / EMR": ["ehr", "emr", "epic", "cerner", "medical records"],
    "HIPAA": ["hipaa"],
    "Nursing (RN/LPN)": ["registered nurse", "rn", "lpn", "nursing"],
    "Medical Billing & Coding": ["medical billing", "icd-10", "cpt", "medical coding"],
    "CPR / BLS": ["cpr", "bls", "acls"],
    "Pharmacy / Lab": ["pharmacy", "pharmacology", "laboratory", "diagnostics"],
    # Design, Education, Legal, Hospitality & Trades
    "Adobe Creative Suite": ["photoshop", "illustrator", "indesign", "adobe creative"],
    "UI/UX & Figma": ["figma", "ui/ux", "ux design", "wireframing", "wireframes"],
    "Video / Photography": ["premiere", "after effects", "video editing", "photography"],
    "Curriculum & Teaching": ["curriculum", "lesson planning", "lesson plans", "classroom management", "tutoring"],
    "Legal Research": ["legal research", "litigation", "contract drafting", "contract review", "paralegal"],
    "Culinary / Food Safety": ["culinary", "food safety", "servsafe", "menu planning", "catering"],
    "Aviation / Maintenance": ["aviation", "faa", "aircraft maintenance", "avionics"],
    "Fitness / Coaching": ["personal training", "nutrition", "fitness", "wellness"],
    "Leadership": ["leadership", "team management", "mentoring"],
    "Communication": ["communication", "presentation skills", "public speaking"],
}

# Build O(1) hash lookup tables for 1-, 2-, and 3-word skill phrases (no regex backtracking)
_UNIGRAM_SKILLS: dict[str, str] = {}
_BIGRAM_SKILLS: dict[tuple[str, str], str] = {}
_TRIGRAM_SKILLS: dict[tuple[str, str, str], str] = {}

for _skill_name, _phrases in SKILL_PHRASES.items():
    for _phrase in _phrases:
        _parts = _phrase.split()
        if len(_parts) == 1:
            _UNIGRAM_SKILLS[_parts[0]] = _skill_name
        elif len(_parts) == 2:
            _BIGRAM_SKILLS[(_parts[0], _parts[1])] = _skill_name
        elif len(_parts) == 3:
            _TRIGRAM_SKILLS[(_parts[0], _parts[1], _parts[2])] = _skill_name

_SKILL_TOKEN_RE = re.compile(r"\.[a-z]+|[a-z0-9][a-z0-9+#./&-]*")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_PHONE_RE = re.compile(r"(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_NON_ALPHA_RE = re.compile(r"[^a-z0-9+#.\s]")
_WS_RE = re.compile(r"\s+")


@lru_cache(maxsize=1)
def _get_nlp_tools() -> tuple[set[str], WordNetLemmatizer]:
    try:
        sw = set(stopwords.words("english"))
    except LookupError:
        import nltk
        nltk.download("stopwords", quiet=True)
        sw = set(stopwords.words("english"))
    try:
        lemmatizer = WordNetLemmatizer()
        lemmatizer.lemmatize("running")
    except LookupError:
        import nltk
        nltk.download("wordnet", quiet=True)
        nltk.download("omw-1.4", quiet=True)
        lemmatizer = WordNetLemmatizer()
    return sw, lemmatizer


@lru_cache(maxsize=65536)
def _lemmatize_token(token: str) -> str:
    _, lemmatizer = _get_nlp_tools()
    return lemmatizer.lemmatize(token)


def strip_pii(text: str) -> str:
    """Remove emails, phone numbers, and URLs from raw resume or job text."""
    if not text:
        return ""
    text = _EMAIL_RE.sub(" ", text)
    text = _PHONE_RE.sub(" ", text)
    text = _URL_RE.sub(" ", text)
    return text


def clean_text(text: str, *, lemmatize: bool = True) -> str:
    """Strip HTML, remove PII, lowercase, drop stopwords, and lemmatize."""
    if not isinstance(text, str) or not text.strip():
        return ""
    text = html.unescape(text)
    text = _HTML_TAG_RE.sub(" ", text)
    text = strip_pii(text)
    text = text.lower()
    text = _NON_ALPHA_RE.sub(" ", text)
    tokens = _WS_RE.split(text.strip())

    sw, _ = _get_nlp_tools()
    cleaned: list[str] = []
    for tok in tokens:
        tok = tok.strip(".")
        if not tok or tok in sw:
            continue
        if len(tok) == 1 and tok not in {"c", "r"}:
            continue
        if tok.isdigit():
            continue
        if lemmatize:
            tok = _lemmatize_token(tok)
        cleaned.append(tok)
    return " ".join(cleaned)


def extract_skills(text: str) -> list[str]:
    """Return sorted canonical skill names present in the text via O(N) n-gram hashing."""
    if not isinstance(text, str) or not text.strip():
        return []
    tokens = [t.rstrip(".,;:") for t in _SKILL_TOKEN_RE.findall(text.lower())]
    n = len(tokens)
    found: set[str] = set()
    for i, tok in enumerate(tokens):
        skill = _UNIGRAM_SKILLS.get(tok)
        if skill:
            found.add(skill)
        if i + 1 < n:
            skill2 = _BIGRAM_SKILLS.get((tok, tokens[i + 1]))
            if skill2:
                found.add(skill2)
        if i + 2 < n:
            skill3 = _TRIGRAM_SKILLS.get((tok, tokens[i + 1], tokens[i + 2]))
            if skill3:
                found.add(skill3)
    return sorted(found)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from an uploaded PDF completely in memory (never written to disk)."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()
