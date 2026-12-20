
# Return Fraud Detection System

## Project Overview
The Return Fraud Detection System is a Python Flask-based web application that identifies potentially fraudulent product return requests using a rule-based risk scoring mechanism.

The system automatically approves low-risk requests and sends medium-risk and high-risk requests to staff for manual verification.

## Features
- Customer registration and login
- Return request submission
- Automated fraud risk score calculation
- Low, Medium and High Risk classification
- Automatic approval for low-risk requests
- Staff review and Accept/Reject functionality
- Unique return tracking ID generation
- Estimated pickup date generation
- Customer return status tracking
- Staff dashboard and analytics

## Technologies Used
- Python
- Flask
- HTML
- CSS
- SQLite
- Git and GitHub

## Fraud Detection Methodology

The system calculates a risk score using the following factors:

| Factor | Risk Points |
|---|---:|
| Account age below 30 days | 15 |
| Item value above ₹20,000 | 10 |
| Previous returns above 5 | 15 |
| Changed Mind return reason | 5 |
| Package weight difference above 200g | 25 |
| Banned devices detected | 20 |
| New payment card | 10 |

### Risk Classification
- 0–30: Low Risk
- 31–70: Medium Risk
- 71–100: High Risk

Low-risk requests are automatically approved. Medium-risk and high-risk requests are sent to staff for verification.

## Project Structure

```text
3-1 project/
│
├── app.py
├── database.py
├── fraud_engine.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── database/
├── static/
│   └── style.css
│
└── templates/
    ├── analytics.html
    ├── base.html
    ├── customer_dashboard.html
    ├── login.html
    ├── register.html
    ├── result.html
    ├── return_request.html
    ├── staff_dashboard.html
    └── staff_login.html
```

## Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/sathvikathammineni/RETURN-FRAUD-DETECTION-SYSTEM.git
```

### 2. Open the project folder

```bash
cd RETURN-FRAUD-DETECTION-SYSTEM
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python app.py
```

### 5. Open in browser

```text
http://127.0.0.1:5000/
```

## Future Enhancements
- Machine learning-based fraud prediction
- Advanced fraud pattern analysis
- Email notifications for return status updates
- Improved reporting and analytics

## Author
**T. Sathvika**

Return Fraud Detection System
