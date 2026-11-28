# ExpenseAI

### AI-Powered Personal Finance & Expense Management System

ExpenseAI is a full-stack personal finance application designed to help users
track their income and expenses, manage budgets, monitor financial goals,
analyze spending patterns, and receive intelligent financial insights.

The project combines web development, file-based data storage,
data analytics, and machine learning into a single financial management
platform.

---

## Features

### Authentication
- User registration and login
- Secure password hashing using Bcrypt
- Session-based authentication using Flask-Login
- Protected dashboard routes

### Expense & Income Management
- Record income and expenses
- Categorize transactions
- Track transaction dates and payment methods
- Maintain personal transaction history

### Financial Management
- Monthly budget management
- Financial goal tracking
- Recurring transaction management
- Income and expense summaries

### Analytics
- Spending trend visualization
- Category-wise expense analysis
- Monthly financial summaries
- Savings analysis

### Machine Learning
- Spending pattern analysis
- Unusual transaction detection
- Personalized financial insights
- Data-driven spending recommendations

---

## Tech Stack

### Backend
- Python
- Flask
- Flask-Login
- Flask-Bcrypt

### Data Storage
- JSON file (no database server or SQL)

### Data & Machine Learning
- Pandas
- NumPy
- Scikit-learn
- Matplotlib

### Frontend
- HTML5
- CSS3
- Jinja2
- Responsive UI

### Development Tools
- Git
- GitHub
- Visual Studio Code
- Python Virtual Environment

---

## Project Architecture

```text
ExpenseAI/
├── app.py, config.py, extensions.py
├── services.py, security.py, storage.py, utils.py
├── requirements.txt, run.bat, .env.example
├── database/   data.json (your saved data, created on first use)
├── ml/         insights.py (analysis, charts, anomaly detection)
├── models/     user, category, transaction, budget,
│               recurring_transaction, financial_goal
├── routes/     auth, dashboard, transactions, budgets, goals, recurring
├── static/     css/style.css
└── templates/  HTML pages
```

---

## How to Run

Requirements: Python 3. No database server is needed.

### Windows
Double-click `run.bat`. On the first run it installs the packages, then opens the site.

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000/ and register a new account.

This setup is for local use. Do not expose the debug server to a network.
