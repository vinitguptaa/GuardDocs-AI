import os

import joblib
import numpy as np
from flask import current_app


FEATURE_NAMES = [
    "stress_level",
    "anxiety_level",
    "depression_level",
    "sleep_hours",
    "social_interaction",
    "mood_level",
    "appetite_change",
    "concentration_level",
    "fatigue_level",
]


def parse_prediction_form(form):
    values = {}
    for field in FEATURE_NAMES:
        raw_value = form.get(field, "").strip()
        if raw_value == "":
            raise ValueError("Please answer every question before submitting.")
        values[field] = float(raw_value) if field == "sleep_hours" else int(raw_value)
    return values


def load_model():
    model_path = current_app.config["MODEL_PATH"]
    if not os.path.exists(model_path):
        raise FileNotFoundError("ML model not found. Run: python model/train_model.py")
    return joblib.load(model_path)


def predict_risk(features):
    pipeline = load_model()
    row = np.array([[features[name] for name in FEATURE_NAMES]])
    prediction = pipeline.predict(row)[0]
    probabilities = pipeline.predict_proba(row)[0]
    confidence = round(float(probabilities.max() * 100), 2)
    return prediction, confidence
