"""
app.py
============================================================
Online Quiz & Examination System  -  Main Flask application
------------------------------------------------------------
This single file contains all the backend logic:
  * Database connection helper
  * Authentication (register / login / logout)
  * Role-based access control (student vs admin)
  * Student routes (dashboard, quizzes, attempt, result, profile)
  * Admin routes (CRUD for quizzes, questions, students, results)

Security notes:
  * Passwords are hashed with Werkzeug (never stored in plain text).
  * All database queries use parameterized queries (%s placeholders)
    to prevent SQL injection.
  * Sessions store only the user id / role; access is checked with
    decorators before every protected route.
============================================================
"""

from functools import wraps
from datetime import datetime

import mysql.connector
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, abort
)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config

# ------------------------------------------------------------
# App setup
# ------------------------------------------------------------
app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY


# ------------------------------------------------------------
# Database helper
# ------------------------------------------------------------
def get_db():
    """
    Open a new MySQL connection.
    We open a fresh connection per request for simplicity, which is
    perfectly fine for a small college project.
    """
    return mysql.connector.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        port=Config.MYSQL_PORT,
    )


def query_db(sql, args=(), one=False, commit=False):
    """
    Small helper that runs a query and returns results as dictionaries.

    sql     -> the SQL string with %s placeholders
    args    -> tuple of values that replace the placeholders (safe from injection)
    one     -> if True, return a single row (or None)
    commit  -> if True, commit the transaction (for INSERT/UPDATE/DELETE)
    """
    conn = get_db()
    cursor = conn.cursor(dictionary=True)   # dictionary=True -> rows as dicts
    try:
        cursor.execute(sql, args)
        if commit:
            conn.commit()
            last_id = cursor.lastrowid
            return last_id
        rows = cursor.fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        cursor.close()
        conn.close()


# ------------------------------------------------------------
# Access-control decorators
# ------------------------------------------------------------
def login_required(f):
    """Ensure a student (or any logged-in user) is present in session."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    """Ensure the logged-in user has the admin role."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session or session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return wrapper


# ============================================================
# PUBLIC / GENERAL ROUTES
# ============================================================
@app.route("/")
def index():
    """Home / landing page."""
    # Show a few quizzes on the home page as a preview.
    quizzes = query_db("SELECT * FROM quizzes ORDER BY created_at DESC LIMIT 3")
    return render_template("index.html", quizzes=quizzes)


# ============================================================
# STUDENT AUTHENTICATION
# ============================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    """Student registration."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        # --- Input validation ---
        if not name or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template("register.html")
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        # --- Duplicate email check ---
        existing = query_db("SELECT id FROM users WHERE email = %s", (email,), one=True)
        if existing:
            flash("An account with this email already exists.", "danger")
            return render_template("register.html")

        # --- Create the account with a hashed password ---
        hashed = generate_password_hash(password)
        query_db(
            "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, 'student')",
            (name, email, hashed),
            commit=True,
        )
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Student login."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = query_db("SELECT * FROM users WHERE email = %s", (email,), one=True)

        # Verify user exists, password matches, and role is student.
        if user and user["role"] == "student" and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            flash("Welcome back, %s!" % user["name"], "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Log out any user (student or admin)."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ============================================================
# STUDENT AREA
# ============================================================
@app.route("/dashboard")
@login_required
def dashboard():
    """Student dashboard with quick stats."""
    uid = session["user_id"]

    total_quizzes = query_db("SELECT COUNT(*) AS c FROM quizzes", one=True)["c"]
    attempts = query_db("SELECT COUNT(*) AS c FROM results WHERE user_id = %s", (uid,), one=True)["c"]
    passed = query_db(
        "SELECT COUNT(*) AS c FROM results WHERE user_id = %s AND status = 'Pass'",
        (uid,), one=True
    )["c"]

    # Best (highest) percentage the student has scored so far.
    best = query_db(
        "SELECT MAX(percentage) AS best FROM results WHERE user_id = %s",
        (uid,), one=True
    )["best"] or 0

    recent = query_db(
        """SELECT r.*, q.title FROM results r
           JOIN quizzes q ON q.id = r.quiz_id
           WHERE r.user_id = %s
           ORDER BY r.attempted_at DESC LIMIT 5""",
        (uid,)
    )

    stats = {
        "total_quizzes": total_quizzes,
        "attempts": attempts,
        "passed": passed,
        "best": round(float(best), 2),
    }
    return render_template("dashboard.html", stats=stats, recent=recent)


@app.route("/quizzes")
@login_required
def quizzes():
    """List all available quizzes for the student."""
    all_quizzes = query_db("SELECT * FROM quizzes ORDER BY created_at DESC")
    # Attach the real question count for each quiz.
    for q in all_quizzes:
        q["num_questions"] = query_db(
            "SELECT COUNT(*) AS c FROM questions WHERE quiz_id = %s", (q["id"],), one=True
        )["c"]
    return render_template("quizzes.html", quizzes=all_quizzes)


@app.route("/quiz/<int:quiz_id>/instructions")
@login_required
def instructions(quiz_id):
    """Show quiz instructions before starting."""
    quiz = query_db("SELECT * FROM quizzes WHERE id = %s", (quiz_id,), one=True)
    if not quiz:
        abort(404)
    num_questions = query_db(
        "SELECT COUNT(*) AS c FROM questions WHERE quiz_id = %s", (quiz_id,), one=True
    )["c"]
    return render_template("instructions.html", quiz=quiz, num_questions=num_questions)


@app.route("/quiz/<int:quiz_id>/start")
@login_required
def start_quiz(quiz_id):
    """Render the quiz attempt page with all its questions."""
    quiz = query_db("SELECT * FROM quizzes WHERE id = %s", (quiz_id,), one=True)
    if not quiz:
        abort(404)

    questions = query_db(
        "SELECT * FROM questions WHERE quiz_id = %s ORDER BY id", (quiz_id,)
    )
    if not questions:
        flash("This quiz has no questions yet. Please try another quiz.", "warning")
        return redirect(url_for("quizzes"))

    return render_template("quiz.html", quiz=quiz, questions=questions)


@app.route("/quiz/<int:quiz_id>/submit", methods=["POST"])
@login_required
def submit_quiz(quiz_id):
    """
    Grade the submitted quiz, store the result + answers,
    then redirect to the result page.
    """
    uid = session["user_id"]

    quiz = query_db("SELECT * FROM quizzes WHERE id = %s", (quiz_id,), one=True)
    if not quiz:
        abort(404)

    questions = query_db("SELECT * FROM questions WHERE quiz_id = %s ORDER BY id", (quiz_id,))
    if not questions:
        flash("Cannot submit an empty quiz.", "danger")
        return redirect(url_for("quizzes"))

    # --- Grade the quiz ---
    score = 0
    total_marks = 0
    graded = []   # collected to store in the answers table afterwards

    for q in questions:
        total_marks += q["marks"]
        selected = request.form.get("q_%d" % q["id"])   # e.g. 'A', 'B', ... or None
        is_correct = 1 if selected and selected == q["correct_answer"] else 0
        if is_correct:
            score += q["marks"]
        graded.append((q["id"], selected, is_correct))

    percentage = round((score / total_marks) * 100, 2) if total_marks else 0
    status = "Pass" if score >= quiz["passing_marks"] else "Fail"

    # --- Save the result row ---
    result_id = query_db(
        """INSERT INTO results (user_id, quiz_id, score, total_marks, percentage, status)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (uid, quiz_id, score, total_marks, percentage, status),
        commit=True,
    )

    # --- Save each individual answer ---
    for question_id, selected, is_correct in graded:
        query_db(
            """INSERT INTO answers (result_id, question_id, selected_answer, is_correct)
               VALUES (%s, %s, %s, %s)""",
            (result_id, question_id, selected, is_correct),
            commit=True,
        )

    return redirect(url_for("result", result_id=result_id))


@app.route("/result/<int:result_id>")
@login_required
def result(result_id):
    """Show the detailed result of a single attempt."""
    result = query_db(
        """SELECT r.*, q.title AS quiz_title, u.name AS student_name
           FROM results r
           JOIN quizzes q ON q.id = r.quiz_id
           JOIN users u ON u.id = r.user_id
           WHERE r.id = %s""",
        (result_id,), one=True
    )
    if not result:
        abort(404)

    # Security: a student may only view their OWN result (admins can view any).
    if session.get("role") != "admin" and result["user_id"] != session["user_id"]:
        abort(403)

    answers = query_db(
        "SELECT * FROM answers WHERE result_id = %s", (result_id,)
    )
    total_questions = len(answers)
    attempted = sum(1 for a in answers if a["selected_answer"])
    correct = sum(1 for a in answers if a["is_correct"])
    wrong = attempted - correct

    summary = {
        "total_questions": total_questions,
        "attempted": attempted,
        "correct": correct,
        "wrong": wrong,
    }
    return render_template("result.html", result=result, summary=summary)


@app.route("/results")
@login_required
def previous_results():
    """List all previous attempts of the logged-in student."""
    uid = session["user_id"]
    results = query_db(
        """SELECT r.*, q.title AS quiz_title
           FROM results r
           JOIN quizzes q ON q.id = r.quiz_id
           WHERE r.user_id = %s
           ORDER BY r.attempted_at DESC""",
        (uid,)
    )
    return render_template("results.html", results=results)


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View and update the student's own profile."""
    uid = session["user_id"]

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        new_password = request.form.get("password", "")

        if not name:
            flash("Name cannot be empty.", "danger")
            return redirect(url_for("profile"))

        if new_password:
            if len(new_password) < 6:
                flash("New password must be at least 6 characters.", "danger")
                return redirect(url_for("profile"))
            hashed = generate_password_hash(new_password)
            query_db(
                "UPDATE users SET name = %s, password = %s WHERE id = %s",
                (name, hashed, uid), commit=True
            )
        else:
            query_db("UPDATE users SET name = %s WHERE id = %s", (name, uid), commit=True)

        session["name"] = name
        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile"))

    user = query_db("SELECT * FROM users WHERE id = %s", (uid,), one=True)
    return render_template("profile.html", user=user)


# ============================================================
# ADMIN AUTHENTICATION
# ============================================================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Admin login (separate from student login)."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = query_db("SELECT * FROM users WHERE email = %s", (email,), one=True)
        if user and user["role"] == "admin" and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = "admin"
            flash("Welcome, Admin!", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin credentials.", "danger")

    return render_template("admin/login.html")


# ============================================================
# ADMIN AREA
# ============================================================
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    """Admin overview dashboard with counts."""
    stats = {
        "students": query_db("SELECT COUNT(*) AS c FROM users WHERE role='student'", one=True)["c"],
        "quizzes": query_db("SELECT COUNT(*) AS c FROM quizzes", one=True)["c"],
        "questions": query_db("SELECT COUNT(*) AS c FROM questions", one=True)["c"],
        "attempts": query_db("SELECT COUNT(*) AS c FROM results", one=True)["c"],
    }
    recent = query_db(
        """SELECT r.*, u.name AS student_name, q.title AS quiz_title
           FROM results r
           JOIN users u ON u.id = r.user_id
           JOIN quizzes q ON q.id = r.quiz_id
           ORDER BY r.attempted_at DESC LIMIT 8"""
    )
    return render_template("admin/dashboard.html", stats=stats, recent=recent)


# ---------- Manage students ----------
@app.route("/admin/students")
@admin_required
def admin_students():
    students = query_db(
        "SELECT * FROM users WHERE role = 'student' ORDER BY created_at DESC"
    )
    # Attach attempt count per student.
    for s in students:
        s["attempts"] = query_db(
            "SELECT COUNT(*) AS c FROM results WHERE user_id = %s", (s["id"],), one=True
        )["c"]
    return render_template("admin/students.html", students=students)


@app.route("/admin/students/delete/<int:student_id>", methods=["POST"])
@admin_required
def admin_delete_student(student_id):
    query_db("DELETE FROM users WHERE id = %s AND role = 'student'", (student_id,), commit=True)
    flash("Student deleted.", "info")
    return redirect(url_for("admin_students"))


# ---------- Manage quizzes ----------
@app.route("/admin/quizzes")
@admin_required
def admin_quizzes():
    quizzes = query_db("SELECT * FROM quizzes ORDER BY created_at DESC")
    for q in quizzes:
        q["num_questions"] = query_db(
            "SELECT COUNT(*) AS c FROM questions WHERE quiz_id = %s", (q["id"],), one=True
        )["c"]
    return render_template("admin/quizzes.html", quizzes=quizzes)


@app.route("/admin/quizzes/add", methods=["GET", "POST"])
@admin_required
def admin_add_quiz():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        duration = request.form.get("duration", "0")
        total_marks = request.form.get("total_marks", "0")
        passing_marks = request.form.get("passing_marks", "0")

        if not title:
            flash("Quiz title is required.", "danger")
            return render_template("admin/add_quiz.html", quiz=None)

        query_db(
            """INSERT INTO quizzes (title, description, category, duration, total_marks, passing_marks)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (title, description, category, int(duration or 0),
             int(total_marks or 0), int(passing_marks or 0)),
            commit=True,
        )
        flash("Quiz created. Now add some questions.", "success")
        return redirect(url_for("admin_quizzes"))

    # GET -> blank form (quiz=None means "add" mode)
    return render_template("admin/add_quiz.html", quiz=None)


@app.route("/admin/quizzes/edit/<int:quiz_id>", methods=["GET", "POST"])
@admin_required
def admin_edit_quiz(quiz_id):
    quiz = query_db("SELECT * FROM quizzes WHERE id = %s", (quiz_id,), one=True)
    if not quiz:
        abort(404)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        duration = request.form.get("duration", "0")
        total_marks = request.form.get("total_marks", "0")
        passing_marks = request.form.get("passing_marks", "0")

        if not title:
            flash("Quiz title is required.", "danger")
            return render_template("admin/add_quiz.html", quiz=quiz)

        query_db(
            """UPDATE quizzes SET title=%s, description=%s, category=%s,
               duration=%s, total_marks=%s, passing_marks=%s WHERE id=%s""",
            (title, description, category, int(duration or 0),
             int(total_marks or 0), int(passing_marks or 0), quiz_id),
            commit=True,
        )
        flash("Quiz updated.", "success")
        return redirect(url_for("admin_quizzes"))

    # GET -> pre-filled form (quiz is not None means "edit" mode)
    return render_template("admin/add_quiz.html", quiz=quiz)


@app.route("/admin/quizzes/delete/<int:quiz_id>", methods=["POST"])
@admin_required
def admin_delete_quiz(quiz_id):
    # ON DELETE CASCADE removes related questions/results/answers automatically.
    query_db("DELETE FROM quizzes WHERE id = %s", (quiz_id,), commit=True)
    flash("Quiz deleted.", "info")
    return redirect(url_for("admin_quizzes"))


# ---------- Manage questions ----------
@app.route("/admin/quizzes/<int:quiz_id>/questions")
@admin_required
def admin_questions(quiz_id):
    quiz = query_db("SELECT * FROM quizzes WHERE id = %s", (quiz_id,), one=True)
    if not quiz:
        abort(404)
    questions = query_db("SELECT * FROM questions WHERE quiz_id = %s ORDER BY id", (quiz_id,))
    return render_template("admin/questions.html", quiz=quiz, questions=questions)


@app.route("/admin/quizzes/<int:quiz_id>/questions/add", methods=["POST"])
@admin_required
def admin_add_question(quiz_id):
    quiz = query_db("SELECT id FROM quizzes WHERE id = %s", (quiz_id,), one=True)
    if not quiz:
        abort(404)

    text = request.form.get("question_text", "").strip()
    a = request.form.get("option_a", "").strip()
    b = request.form.get("option_b", "").strip()
    c = request.form.get("option_c", "").strip()
    d = request.form.get("option_d", "").strip()
    correct = request.form.get("correct_answer", "").strip().upper()
    marks = request.form.get("marks", "1")

    if not (text and a and b and c and d) or correct not in ("A", "B", "C", "D"):
        flash("Please fill all question fields and select a valid correct answer.", "danger")
        return redirect(url_for("admin_questions", quiz_id=quiz_id))

    query_db(
        """INSERT INTO questions
           (quiz_id, question_text, option_a, option_b, option_c, option_d, correct_answer, marks)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (quiz_id, text, a, b, c, d, correct, int(marks or 1)),
        commit=True,
    )
    flash("Question added.", "success")
    return redirect(url_for("admin_questions", quiz_id=quiz_id))


@app.route("/admin/questions/edit/<int:question_id>", methods=["POST"])
@admin_required
def admin_edit_question(question_id):
    question = query_db("SELECT * FROM questions WHERE id = %s", (question_id,), one=True)
    if not question:
        abort(404)

    text = request.form.get("question_text", "").strip()
    a = request.form.get("option_a", "").strip()
    b = request.form.get("option_b", "").strip()
    c = request.form.get("option_c", "").strip()
    d = request.form.get("option_d", "").strip()
    correct = request.form.get("correct_answer", "").strip().upper()
    marks = request.form.get("marks", "1")

    if not (text and a and b and c and d) or correct not in ("A", "B", "C", "D"):
        flash("Please fill all question fields and select a valid correct answer.", "danger")
        return redirect(url_for("admin_questions", quiz_id=question["quiz_id"]))

    query_db(
        """UPDATE questions SET question_text=%s, option_a=%s, option_b=%s,
           option_c=%s, option_d=%s, correct_answer=%s, marks=%s WHERE id=%s""",
        (text, a, b, c, d, correct, int(marks or 1), question_id),
        commit=True,
    )
    flash("Question updated.", "success")
    return redirect(url_for("admin_questions", quiz_id=question["quiz_id"]))


@app.route("/admin/questions/delete/<int:question_id>", methods=["POST"])
@admin_required
def admin_delete_question(question_id):
    question = query_db("SELECT quiz_id FROM questions WHERE id = %s", (question_id,), one=True)
    if not question:
        abort(404)
    query_db("DELETE FROM questions WHERE id = %s", (question_id,), commit=True)
    flash("Question deleted.", "info")
    return redirect(url_for("admin_questions", quiz_id=question["quiz_id"]))


# ---------- View / manage results ----------
@app.route("/admin/results")
@admin_required
def admin_results():
    results = query_db(
        """SELECT r.*, u.name AS student_name, u.email, q.title AS quiz_title
           FROM results r
           JOIN users u ON u.id = r.user_id
           JOIN quizzes q ON q.id = r.quiz_id
           ORDER BY r.attempted_at DESC"""
    )
    return render_template("admin/results.html", results=results)


@app.route("/admin/results/delete/<int:result_id>", methods=["POST"])
@admin_required
def admin_delete_result(result_id):
    query_db("DELETE FROM results WHERE id = %s", (result_id,), commit=True)
    flash("Result deleted.", "info")
    return redirect(url_for("admin_results"))


# ============================================================
# ERROR HANDLERS  (user-friendly pages)
# ============================================================
@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403,
                           message="You are not allowed to access this page."), 403


@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404,
                           message="The page or item you requested was not found."), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500,
                           message="Something went wrong on the server."), 500


# Make the current year available to all templates (used in the footer).
@app.context_processor
def inject_now():
    return {"current_year": datetime.now().year}


# ------------------------------------------------------------
# Run the development server
# ------------------------------------------------------------
if __name__ == "__main__":
    # debug=True gives helpful error pages while developing.
    app.run(debug=True, host="0.0.0.0", port=5000)
