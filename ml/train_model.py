
import csv
import os
import io
import joblib

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report


# -------------------------------
# File Paths
# -------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_PATH = os.path.join(BASE_DIR, "dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "cybercrime_model.pkl")


# -------------------------------
# Load Dataset
# -------------------------------

complaints = []
categories = []

print("Dataset path:", DATASET_PATH)

with open(DATASET_PATH, "r", encoding="utf-8-sig") as file:

    content = file.read().lstrip()

    reader = csv.DictReader(io.StringIO(content))

    print("CSV Columns:", reader.fieldnames)

    for row in reader:

        description = row["description"].strip()
        category = row["category"].strip()

        if description and category:
            complaints.append(description)
            categories.append(category)


print("\nDataset loaded successfully!")
print("Total complaints:", len(complaints))


# -------------------------------
# Split Dataset
# -------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    complaints,
    categories,
    test_size=0.25,
    random_state=42,
    stratify=categories
)


# -------------------------------
# Create ML Pipeline
# -------------------------------

model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2)
        )
    ),

    (
        "classifier",
        LogisticRegression(
            max_iter=1000,
            random_state=42
        )
    )
])


# -------------------------------
# Train Model
# -------------------------------

print("\nTraining AI model...")

model.fit(X_train, y_train)

print("Model training completed!")


# -------------------------------
# Test Model
# -------------------------------

predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)

print("\nModel Accuracy:")
print(f"{accuracy * 100:.2f}%")


print("\nClassification Report:")

print(classification_report(
    y_test,
    predictions,
    zero_division=0
))


# -------------------------------
# Save Trained Model
# -------------------------------

joblib.dump(model, MODEL_PATH)

print("\nModel saved successfully!")
print("Model location:", MODEL_PATH)


# -------------------------------
# Test Sample Predictions
# -------------------------------

test_complaints = [
    "Someone stole money from my bank account",
    "I received a fake email asking for my password",
    "Someone created a fake Instagram account using my photos"
]

print("\nSample Predictions:")

for complaint in test_complaints:

    prediction = model.predict([complaint])[0]

    print("\nComplaint:", complaint)
    print("Predicted Category:", prediction)
