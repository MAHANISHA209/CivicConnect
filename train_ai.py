from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB

# Training data
complaints = [
    "Road has many potholes",
    "Road is damaged",
    "Street light is not working",
    "Street light is broken",
    "Garbage is overflowing",
    "Waste is not collected",
    "Water pipe is leaking",
    "Water leakage near my house"
]

categories = [
    "Road Damage",
    "Road Damage",
    "Street Light",
    "Street Light",
    "Garbage",
    "Garbage",
    "Water Leakage",
    "Water Leakage"
]

print("Training data added successfully!")
# Convert text into numerical data
vectorizer = CountVectorizer()

X = vectorizer.fit_transform(complaints)

# Create AI model
model = MultinomialNB()

# Train the model
model.fit(X, categories)

print("AI Model trained successfully!")
# Test new complaints
new_complaints = [
    "There are many potholes on my road",
    "Garbage is not collected",
    "Street light is not working",
    "Water pipe is leaking"
]

# Convert test complaints into numbers
new_data = vectorizer.transform(new_complaints)

# Predict categories
predictions = model.predict(new_data)

# Display results
for complaint, category in zip(new_complaints, predictions):
    print("Complaint:", complaint)
    print("Predicted Category:", category)
    print("--------------------------")
import joblib

# Save trained AI model and vectorizer
joblib.dump(model, "civic_model.pkl")
joblib.dump(vectorizer, "civic_vectorizer.pkl")

print("AI Model saved successfully!")