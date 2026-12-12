import re

SLANG_MAP = {
    "ur": "your",
    "u": "you",
    "r": "are",
    "gr8": "great",
    "pls": "please",
    "plz": "please",
    "msg": "message",
    "txt": "text",
    "thx": "thanks",
    "asap": "as soon as possible",
    "b4": "before",
    "2day": "today",
    "tmrw": "tomorrow",
}

EMOJI_WORDS = {
    "🚨": " alert ",
    "⚠️": " warning ",
    "⚠": " warning ",
    "❗": " urgent ",
    "🎁": " gift ",
    "💰": " money ",
    "🎉": " congratulations ",
    "🔒": " security ",
}

EMAIL_HEADER_PATTERNS = [
    r"\bsubject\s*:",
    r"\bfrom\s*:",
    r"\bto\s*:",
    r"\bdear\s+\w+",
    r"\bregards\b",
    r"\bsincerely\b",
    r"\bbest regards\b",
]


def clean_email(text):
    text = text.lower()
    text = re.sub(r"https?://\S+|www\.\S+", " url ", text)
    text = re.sub(r"\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b", " email ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_sms(text):
    for emoji, word in EMOJI_WORDS.items():
        text = text.replace(emoji, word)

    text = text.lower()
    text = re.sub(r"https?://\S+|www\.\S+", " url ", text)
    text = re.sub(r"\b(?:\+?\d[\d\s\-]{7,}\d)\b", " phone ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    words = [SLANG_MAP.get(w, w) for w in text.split()]
    return " ".join(words)


def detect_channel(text):
    text = text.strip()
    header_hits = sum(1 for pat in EMAIL_HEADER_PATTERNS if re.search(pat, text, re.IGNORECASE))
    if header_hits >= 1 or len(text.split()) > 50:
        return "email"
    return "sms"
