# Online Quiz & Examination System

A complete web-based **Online Quiz & Examination System** built as a
B.Tech CSE / AI-ML 2nd-year mini project. Students can register, attempt
timed multiple-choice quizzes, and get instant auto-graded results, while
an admin can manage quizzes, questions, students, and results.

---

## 1. Project Introduction

This platform lets students take online examinations in a clean, exam-like
interface with a countdown timer, question navigator, and automatic scoring.
Results are stored in a MySQL database and visualised with charts so students
can track their performance over time. Administrators get a separate secure
dashboard to run the whole system.

---

## 2. Features

### Student
- Register, login, and logout
- View available quizzes and instructions
- Attempt quizzes with:
  - One-question-at-a-time navigation (Previous / Next / question navigator)
  - Live countdown timer with **auto-submit** when time runs out
  - Highlighting of answered questions
  - Protection against accidental double submission
- Automatic score calculation
- Detailed result page (correct / wrong / percentage / pass-fail)
- Performance charts (Chart.js)
- View previous attempts
- Update profile (name / password)

### Admin
- Secure separate login
- Dashboard with platform statistics
- Add / edit / delete quizzes (title, description, category, duration, marks)
- Add / edit / delete MCQ questions
- View and delete registered students
- View and delete all quiz attempts / results

### Security
- Passwords stored as **hashes** (Werkzeug PBKDF2) — never plain text
- Session-based authentication
- Role-based access control (students cannot open admin pages)
- Parameterized SQL queries (SQL-injection protection)
- Server-side input validation and friendly error pages

---

## 3. Technologies

| Layer      | Technology                                   |
|------------|----------------------------------------------|
| Frontend   | HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js |
| Backend    | Python, Flask                                |
| Database   | MySQL                                         |
| Editor     | Visual Studio Code                           |

---

## 4. Requirements

- Python 3.9 or newer
- MySQL Server 5.7+ / 8.x
- pip (Python package manager)
- A web browser

---

## 5. Installation Steps

```bash
# 1. Open the project folder in VS Code / terminal
cd online_quiz_system

# 2. (Recommended) Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# 3. Install the Python dependencies
pip install -r requirements.txt
```

---

## 6. MySQL Setup

Make sure your MySQL server is running, then open the `config.py` file and set
your MySQL credentials (or set them as environment variables):

```python
MYSQL_HOST = "localhost"
MYSQL_USER = "root"
MYSQL_PASSWORD = "your_mysql_password"   # <-- change this
MYSQL_DB = "online_quiz_system"
MYSQL_PORT = 3306
```

> Tip: You can instead create a `.env` file in the project root with the same
> variable names (e.g. `MYSQL_PASSWORD=your_mysql_password`) and it will be
> loaded automatically.

---

## 7. Database Setup

Import the provided schema and sample data. This creates the database,
all tables, and inserts 3 sample quizzes (30 questions total) plus the
default accounts.

**Option A — MySQL command line:**
```bash
mysql -u root -p < database.sql
```

**Option B — MySQL Workbench:**
Open `database.sql`, then click **Execute** (the lightning bolt).

---

## 8. How to Run the Flask Server

```bash
python app.py
```

Then open your browser at:

```
http://127.0.0.1:5000
```

---

## 9. Default Login Credentials

| Role    | Email               | Password     |
|---------|---------------------|--------------|
| Admin   | `admin@quiz.com`    | `admin123`   |
| Student | `student@quiz.com`  | `student123` |

> You can also register a brand-new student account from the website.
> These credentials are for demonstration only — change them for real use.

Admin login page: `http://127.0.0.1:5000/admin/login`

---

## 10. Project Structure

```
online_quiz_system/
│
├── app.py                # Main Flask application (all routes + logic)
├── config.py             # Configuration (secret key + MySQL credentials)
├── requirements.txt      # Python dependencies
├── database.sql          # MySQL schema + sample data
│
├── templates/
│   ├── base.html         # Master layout (navbar + footer)
│   ├── index.html        # Home page
│   ├── login.html        # Student login
│   ├── register.html     # Student registration
│   ├── dashboard.html    # Student dashboard
│   ├── quizzes.html      # Available quizzes
│   ├── instructions.html # Quiz instructions
│   ├── quiz.html         # Quiz attempt page
│   ├── result.html       # Single result page
│   ├── results.html      # Previous results + trend chart
│   ├── profile.html      # Student profile
│   ├── error.html        # Friendly error page (403/404/500)
│   └── admin/
│       ├── login.html
│       ├── dashboard.html
│       ├── students.html
│       ├── quizzes.html
│       ├── add_quiz.html   # Used for both Add and Edit
│       ├── questions.html
│       └── results.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   ├── quiz.js         # Timer + navigation + auto-submit
│   │   └── dashboard.js    # Chart.js charts
│   └── images/
│
└── README.md
```

---

## 11. Sample Data

The `database.sql` file seeds:
- **1 admin** and **1 demo student**
- **3 quizzes**: `Python Basics`, `HTML & CSS Fundamentals`, `Data Structures`
- **10 questions per quiz** (30 questions total)

---

## 12. Screenshots

_Add your own screenshots here after running the project._

| Page | Screenshot |
|------|------------|
| Home | `static/images/home.png` |
| Student Dashboard | `static/images/dashboard.png` |
| Quiz Attempt | `static/images/quiz.png` |
| Result | `static/images/result.png` |
| Admin Dashboard | `static/images/admin.png` |

---

## 13. Future Enhancements

- Question randomisation and shuffled options
- Support for other question types (true/false, multiple-select, descriptive)
- Negative marking option
- Export results to PDF / Excel
- Email notifications and password reset via email
- Leaderboards and quiz categories/filtering
- Image-based questions
- REST API + mobile app

---

## 14. Troubleshooting

- **`Access denied for user 'root'@'localhost'`** → wrong MySQL password in `config.py`.
- **`Unknown database 'online_quiz_system'`** → you have not imported `database.sql` yet.
- **`ModuleNotFoundError`** → run `pip install -r requirements.txt` inside your virtual environment.
- **Sample logins don't work** → make sure you imported the latest `database.sql` (it contains valid password hashes).

---

Made as a mini project for **B.Tech CSE / AI-ML (2nd Year)**.
