import re
from urllib.parse import urlparse

URGENCY_WORDS = [
    "urgent", "immediately", "act now", "limited time", "within 24 hours",
    "account suspended", "account blocked", "final warning", "expire",
    "expired", "verify immediately", "temporarily frozen", "deactivated",
]

CREDENTIAL_WORDS = [
    "password", "username", "login", "sign in", "credentials",
    "verify identity", "confirm identity", "account details", "cvv",
]

FINANCIAL_WORDS = [
    "bank", "payment", "credit card", "debit card", "upi",
    "wallet", "refund", "cash prize", "money", "transaction", "loan", "kyc",
]

OTP_WORDS = [
    "otp", "one time password", "verification code", "security code", "pin",
]

PRIZE_WORDS = [
    "winner", "won", "congratulations", "free gift", "cash prize",
    "lottery", "reward", "claim now", "jackpot",
]

SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".loan", ".work", ".gq", ".tk", ".ml", ".cf")
URL_SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "cutt.ly")


def extract_urls(text):
    raw_urls = re.findall(r"https?://[^\s]+|www\.[^\s]+", text, re.IGNORECASE)
    return [u.rstrip(".,)!?;:'\"") for u in raw_urls]


def find_keywords(text, keywords):
    text_lower = text.lower()
    matched = []
    for kw in keywords:
        if re.search(rf"\b{re.escape(kw)}\b", text_lower):
            matched.append(kw)
    return matched


def check_url(url):
    reasons = []
    score = 0

    parsed_url = url if "://" in url else f"http://{url}"
    domain = urlparse(parsed_url).netloc.lower().split(":")[0]

    if any(domain == s or domain.endswith(f".{s}") for s in URL_SHORTENERS):
        score += 25
        reasons.append("Shortened URL used")

    for tld in SUSPICIOUS_TLDS:
        if domain.endswith(tld):
            score += 25
            reasons.append(f"Suspicious domain extension ({tld})")
            break

    if re.match(r"^(?:\d{1,3}\.){3}\d{1,3}$", domain):
        score += 30
        reasons.append("IP address used instead of domain name")

    if domain.count("-") >= 2:
        score += 15
        reasons.append("Multiple hyphens in domain name")

    return {"url": url, "risk_score": min(score, 100), "reasons": reasons}


def extract_rule_features(text):
    urls = extract_urls(text)
    url_analysis = [check_url(u) for u in urls]

    urgency = find_keywords(text, URGENCY_WORDS)
    credentials = find_keywords(text, CREDENTIAL_WORDS)
    financial = find_keywords(text, FINANCIAL_WORDS)
    otp = find_keywords(text, OTP_WORDS)
    prizes = find_keywords(text, PRIZE_WORDS)

    # Normal bank OTP messages warn users not to share their OTP and have no links
    text_lower = text.lower()
    is_otp_warning_only = (
        ("do not share" in text_lower or "never share" in text_lower)
        and not urls
        and not credentials
    )
    if is_otp_warning_only:
        otp = []

    score = 0
    score += min(len(urgency) * 10, 25)
    score += min(len(credentials) * 14, 28)
    score += min(len(financial) * 8, 20)
    score += min(len(otp) * 12, 24)
    score += min(len(prizes) * 9, 20)

    if url_analysis:
        score += max(item["risk_score"] for item in url_analysis) * 0.4

    risk_score = min(round(score), 100)

    reasons = []
    if urgency:
        reasons.append(f"Urgency wording: {', '.join(urgency)}")
    if credentials:
        reasons.append(f"Credential request: {', '.join(credentials)}")
    if financial:
        reasons.append(f"Financial keywords: {', '.join(financial)}")
    if otp:
        reasons.append(f"OTP / PIN request: {', '.join(otp)}")
    if prizes:
        reasons.append(f"Prize / reward wording: {', '.join(prizes)}")

    for item in url_analysis:
        for reason in item["reasons"]:
            reasons.append(f"{reason}: {item['url']}")

    return {
        "risk_score": risk_score,
        "urls": urls,
        "url_analysis": url_analysis,
        "urgency": urgency,
        "credentials": credentials,
        "financial": financial,
        "otp": otp,
        "prizes": prizes,
        "reasons": reasons,
    }
