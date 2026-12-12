import os
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

from src.preprocess import clean_email, clean_sms

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODELS_DIR = os.path.join(BASE_DIR, "models")


def train_channel_model(name, csv_name, cleaner, vectorizer_kwargs, model_file, vec_file):
    data_path = os.path.join(DATA_DIR, csv_name)
    df = pd.read_csv(data_path).dropna(subset=["text", "label"])
    df["cleaned"] = df["text"].apply(cleaner)

    X_train, X_test, y_train, y_test = train_test_split(
        df["cleaned"],
        df["label"],
        test_size=0.25,
        random_state=42,
        stratify=df["label"],
    )

    vectorizer = TfidfVectorizer(**vectorizer_kwargs)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    model = LogisticRegression(max_iter=1000, random_state=42, class_weight="balanced")
    model.fit(X_train_vec, y_train)

    preds = model.predict(X_test_vec)
    acc = accuracy_score(y_test, preds) * 100

    print(f"\n[{name}] Samples: {len(df)} | Accuracy: {acc:.2f}%")
    print(classification_report(y_test, preds, zero_division=0))

    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(model, os.path.join(MODELS_DIR, model_file))
    joblib.dump(vectorizer, os.path.join(MODELS_DIR, vec_file))


def main():
    train_channel_model(
        name="Email Model",
        csv_name="email_dataset.csv",
        cleaner=clean_email,
        vectorizer_kwargs={"ngram_range": (1, 2), "max_features": 5000, "sublinear_tf": True},
        model_file="email_model.pkl",
        vec_file="email_vectorizer.pkl",
    )

    train_channel_model(
        name="SMS/WhatsApp Model",
        csv_name="sms_dataset.csv",
        cleaner=clean_sms,
        vectorizer_kwargs={"analyzer": "char_wb", "ngram_range": (3, 5), "max_features": 5000, "sublinear_tf": True},
        model_file="sms_model.pkl",
        vec_file="sms_vectorizer.pkl",
    )

    print("Saved models to models/")


if __name__ == "__main__":
    main()
