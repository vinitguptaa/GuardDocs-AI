import os

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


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


def label_risk(row):
    stress, anxiety, depression, sleep, social, mood, appetite, concentration, fatigue = row
    score = (
        stress * 1.3
        + anxiety * 1.2
        + depression * 1.4
        + fatigue
        + appetite * 0.55
        + (10 - concentration) * 0.9
        + (10 - mood) * 1.1
        + (10 - social) * 0.65
        + max(0, 7 - sleep) * 1.4
    )
    if score >= 48:
        return "High Risk"
    if score >= 32:
        return "Medium Risk"
    return "Low Risk"


def build_dataset(seed=42, rows=900):
    rng = np.random.default_rng(seed)
    data = []
    for _ in range(rows):
        stress = rng.integers(1, 11)
        anxiety = rng.integers(1, 11)
        depression = rng.integers(1, 11)
        sleep = round(float(rng.uniform(3, 10)), 1)
        social = rng.integers(1, 11)
        mood = rng.integers(1, 11)
        appetite = rng.integers(1, 11)
        concentration = rng.integers(1, 11)
        fatigue = rng.integers(1, 11)
        data.append([stress, anxiety, depression, sleep, social, mood, appetite, concentration, fatigue])

    x = np.array(data)
    y = np.array([label_risk(row) for row in x])
    return x, y


def train():
    x, y = build_dataset()
    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    pipeline = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("classifier", RandomForestClassifier(n_estimators=160, random_state=42)),
        ]
    )
    pipeline.fit(x_train, y_train)

    predictions = pipeline.predict(x_test)
    accuracy = accuracy_score(y_test, predictions)
    report = classification_report(y_test, predictions)

    os.makedirs(os.path.dirname(__file__), exist_ok=True)
    model_path = os.path.join(os.path.dirname(__file__), "mental_health_model.joblib")
    joblib.dump(pipeline, model_path)

    metrics_path = os.path.join(os.path.dirname(__file__), "metrics.txt")
    with open(metrics_path, "w", encoding="utf-8") as metrics:
        metrics.write(f"Accuracy: {accuracy:.4f}\n\n")
        metrics.write(report)

    print(f"Model saved to {model_path}")
    print(f"Accuracy: {accuracy:.4f}")
    print(report)


if __name__ == "__main__":
    train()
