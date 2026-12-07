# CivicConnect – Crowdsourced Civic Issue Reporting and Resolution System

## About the Project

CivicConnect is a web-based platform designed to help citizens report public issues such as road damage, garbage overflow, streetlight problems, and water leakage.

Citizens can submit complaints with descriptions, photos, and location details. Administrators can verify complaints and assign them to the appropriate officers. Officers can update complaint status, helping citizens track the resolution process.

## Objectives

- Make public issue reporting easier.
- Improve communication between citizens and authorities.
- Provide transparent complaint tracking.
- Use AI to classify complaints automatically.
- Help administrators assign complaints to the appropriate departments.

## Features

### Citizen Module
- Citizen registration and login.
- Submit complaints with descriptions and photos.
- Select location using an interactive map.
- View submitted complaints.
- Track complaint status.

### Admin Module
- Secure admin login.
- View all submitted complaints.
- Verify and manage complaints.
- Assign complaints to officers.
- Monitor complaint status.

### Officer Module
- Secure officer login.
- View assigned complaints.
- Update complaint status.
- Manage complaint resolution.

### AI-Based Complaint Classification
- Automatically predicts complaint categories from descriptions.
- Supports Road Damage, Garbage, Street Light, and Water Leakage.
- Helps with complaint categorization and assignment.

## Technologies Used

| Category | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Database | PostgreSQL |
| Machine Learning | Scikit-learn |
| AI Model Storage | Joblib |
| Map Integration | Leaflet, OpenStreetMap |
| Development Tool | Visual Studio Code |

## Project Structure

```text
CivicConnect/
│
├── app.py
├── train_ai.py
├── requirements.txt
├── civic_model.pkl
├── civic_vectorizer.pkl
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── citizen_dashboard.html
│   ├── admin.html
│   ├── officer_login.html
│   ├── officer_dashboard.html
│   ├── create_officer.html
│   └── success.html
│
├── uploads
