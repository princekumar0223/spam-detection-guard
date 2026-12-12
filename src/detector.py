import os
from functools import lru_cache
import joblib

from src.preprocess import clean_email, clean_sms, detect_channel
from src.rules import extract_rule_features

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")


@lru_cache(maxsize=1)
def load_models():
    paths = {
        "email_model": os.path.join(MODELS_DIR, "email_model.pkl"),
        "email_vec": os.path.join(MODELS_DIR, "email_vectorizer.pkl"),
        "sms_model": os.path.join(MODELS_DIR, "sms_model.pkl"),
        "sms_vec": os.path.join(MODELS_DIR, "sms_vectorizer.pkl"),
    }

    for path in paths.values():
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Missing model file: {path}. Run 'python train.py' first."
            )

    return {name: joblib.load(path) for name, path in paths.items()}


def predict_ml(text, channel):
    models = load_models()
    if channel == "email":
        cleaned = clean_email(text)
        model, vec = models["email_model"], models["email_vec"]
    else:
        cleaned = clean_sms(text)
        model, vec = models["sms_model"], models["sms_vec"]

    features = vec.transform([cleaned])
    probs = model.predict_proba(features)[0]
    pred = model.predict(features)[0]

    breakdown = {cls: round(float(p) * 100, 2) for cls, p in zip(model.classes_, probs)}
    confidence = round(max(probs) * 100, 2)

    return {
        "prediction": pred,
        "confidence": confidence,
        "probabilities": breakdown,
    }


def get_threat_level(score):
    if score < 25:
        return "LOW"
    if score < 50:
        return "MEDIUM"
    if score < 75:
        return "HIGH"
    return "CRITICAL"


def get_recommendation(prediction, channel):
    if prediction == "safe":
        return "No major threat signs found. Still double-check unexpected links or requests."
    if prediction == "spam":
        return "Looks like promotional spam. Avoid clicking offers or replying to unknown senders."
    if channel == "email":
        return "Likely phishing email. Do not click links, download attachments, or enter passwords."
    return "Likely smishing message. Do not open the link or share any OTP, PIN, or card details."


def analyze_message(text, channel="auto"):
    if channel == "auto":
        channel = detect_channel(text)

    ml = predict_ml(text, channel)
    rules = extract_rule_features(text)

    phishing_prob = ml["probabilities"].get("phishing", 0.0)
    spam_prob = ml["probabilities"].get("spam", 0.0)
    ml_risk = min(phishing_prob + spam_prob * 0.4, 100.0)

    hybrid_score = round(min(ml_risk * 0.6 + rules["risk_score"] * 0.4, 100.0), 2)

    ml_pred = ml["prediction"].lower()
    has_suspicious_url = any(u["risk_score"] > 0 for u in rules["url_analysis"])

    if (rules["credentials"] or rules["otp"]) and rules["urls"] and (has_suspicious_url or rules["urgency"] or rules["financial"]):
        final_pred = "phishing"
    elif hybrid_score >= 65 or (hybrid_score >= 48 and len(rules["reasons"]) >= 2 and ml_pred != "spam"):
        final_pred = "phishing"
    elif ml_pred == "phishing":
        final_pred = "phishing"
    elif ml_pred == "spam" or (rules["prizes"] and hybrid_score >= 35):
        final_pred = "spam"
    elif rules["urgency"] and hybrid_score >= 45:
        final_pred = "spam"
    else:
        final_pred = "safe"

    reasons = [
        f"Classifier predicted {ml_pred.upper()} ({ml['confidence']:.1f}% confidence)"
    ]
    reasons.extend(rules["reasons"])

    if final_pred == "safe" and not rules["reasons"]:
        reasons.append("No suspicious keywords or risky URLs detected")

    return {
        "channel": "Email" if channel == "email" else "SMS / WhatsApp",
        "final_prediction": final_pred,
        "threat_level": get_threat_level(hybrid_score),
        "risk_score": hybrid_score,
        "ml_prediction": ml_pred,
        "ml_confidence": ml["confidence"],
        "probabilities": ml["probabilities"],
        "rule_score": rules["risk_score"],
        "reasons": reasons,
        "url_analysis": rules["url_analysis"],
        "recommendation": get_recommendation(final_pred, channel),
    }
