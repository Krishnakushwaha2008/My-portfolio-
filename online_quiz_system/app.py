"""
app.py
============================================================
Online Quiz & Examination System  -  Main Flask application
------------------------------------------------------------
DATABASE: Google Cloud Firestore (via the Firebase Admin SDK).

This single file contains all the backend logic:
  * Authentication (register / login / logout)
  * Role-based access control (student vs admin)
  * Student routes (dashboard, quizzes, attempt, result, profile)
  * Admin routes (CRUD for quizzes, questions, students, results)

Security notes:
  * Passwords are hashed with Werkzeug (never stored in plain text).
  * Firestore is a NoSQL document store, so there is no SQL and
    therefore no SQL-injection surface. We still validate every input.
  * Sessions store only the user id / role; access is checked with
    decorators before every protected route.

Firestore vs MySQL differences to keep in mind:
  * Document ids are STRINGS (not auto-increment ints), so all the
    <int:...> route converters became <string:...> (the default).
  * There are no JOINs; we fetch related documents by their stored id.
  * There are no foreign-key cascades; when we delete a quiz we also
    delete its questions / results / answers ourselves.
============================================================
"""

from functools import wraps
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, abort
)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
import firebase_db as db   # our small Firestore helper module

# ------------------------------------------------------------
# App setup
# ------------------------------------------------------------
app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY

# Initialise Firebase once at startup so the first request is fast.
db.init_firebase()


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


# ------------------------------------------------------------
# Small helper: attach the question count to a quiz dict.
# ------------------------------------------------------------
def _attach_question_count(quiz):
    quiz["num_questions"] = db.count("questions", "quiz_id", quiz["id"])
    return quiz


# ============================================================
# PUBLIC / GENERAL ROUTES
# ============================================================
@app.route("/")
def index():
    """Home / landing page."""
    # Show a few quizzes on the home page as a preview.
    quizzes = db.get_all("quizzes", order_by="created_at", direction="DESC", limit=3)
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
        existing = db.find_one("users", "email", email)
        if existing:
            flash("An account with this email already exists.", "danger")
            return render_template("register.html")

        # --- Create the account with a hashed password ---
        db.add_doc("users", {
            "name": name,
            "email": email,
            "password": generate_password_hash(password),
            "role": "student",
            "created_at": db.SERVER_TIMESTAMP,
        })
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Student login."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = db.find_one("users", "email", email)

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

    total_quizzes = db.count("quizzes")

    my_results = db.query_where(
        "results", "user_id", uid, order_by="attempted_at", direction="DESC"
    )
    attempts = len(my_results)
    passed = sum(1 for r in my_results if r.get("status") == "Pass")
    best = max((float(r.get("percentage") or 0) for r in my_results), default=0)

    # Attach the quiz title to the 5 most recent results.
    recent = my_results[:5]
    for r in recent:
        quiz = db.get_doc("quizzes", r.get("quiz_id"))
        r["title"] = quiz["title"] if quiz else "Deleted quiz"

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
    all_quizzes = db.get_all("quizzes", order_by="created_at", direction="DESC")
    for q in all_quizzes:
        _attach_question_count(q)
    return render_template("quizzes.html", quizzes=all_quizzes)


@app.route("/quiz/<quiz_id>/instructions")
@login_required
def instructions(quiz_id):
    """Show quiz instructions before starting."""
    quiz = db.get_doc("quizzes", quiz_id)
    if not quiz:
        abort(404)
    num_questions = db.count("questions", "quiz_id", quiz_id)
    return render_template("instructions.html", quiz=quiz, num_questions=num_questions)


@app.route("/quiz/<quiz_id>/start")
@login_required
def start_quiz(quiz_id):
    """Render the quiz attempt page with all its questions."""
    quiz = db.get_doc("quizzes", quiz_id)
    if not quiz:
        abort(404)

    questions = db.query_where("questions", "quiz_id", quiz_id,
                               order_by="created_at", direction="ASC")
    if not questions:
        flash("This quiz has no questions yet. Please try another quiz.", "warning")
        return redirect(url_for("quizzes"))

    return render_template("quiz.html", quiz=quiz, questions=questions)


@app.route("/quiz/<quiz_id>/submit", methods=["POST"])
@login_required
def submit_quiz(quiz_id):
    """
    Grade the submitted quiz, store the result + answers,
    then redirect to the result page.
    """
    uid = session["user_id"]

    quiz = db.get_doc("quizzes", quiz_id)
    if not quiz:
        abort(404)

    questions = db.query_where("questions", "quiz_id", quiz_id,
                               order_by="created_at", direction="ASC")
    if not questions:
        flash("Cannot submit an empty quiz.", "danger")
        return redirect(url_for("quizzes"))

    # --- Grade the quiz ---
    score = 0
    total_marks = 0
    graded = []   # collected to store in the answers collection afterwards

    for q in questions:
        marks = int(q.get("marks") or 0)
        total_marks += marks
        selected = request.form.get("q_%s" % q["id"])   # 'A'..'D' or None
        is_correct = 1 if selected and selected == q["correct_answer"] else 0
        if is_correct:
            score += marks
        graded.append((q["id"], selected, is_correct))

    percentage = round((score / total_marks) * 100, 2) if total_marks else 0
    status = "Pass" if score >= int(quiz.get("passing_marks") or 0) else "Fail"

    # --- Save the result document ---
    result_id = db.add_doc("results", {
        "user_id": uid,
        "quiz_id": quiz_id,
        "score": score,
        "total_marks": total_marks,
        "percentage": percentage,
        "status": status,
        "attempted_at": db.SERVER_TIMESTAMP,
    })

    # --- Save each individual answer ---
    for question_id, selected, is_correct in graded:
        db.add_doc("answers", {
            "result_id": result_id,
            "question_id": question_id,
            "selected_answer": selected,
            "is_correct": is_correct,
        })

    return redirect(url_for("result", result_id=result_id))


@app.route("/result/<result_id>")
@login_required
def result(result_id):
    """Show the detailed result of a single attempt."""
    result = db.get_doc("results", result_id)
    if not result:
        abort(404)

    # Security: a student may only view their OWN result (admins can view any).
    if session.get("role") != "admin" and result["user_id"] != session["user_id"]:
        abort(403)

    # Enrich with quiz title and student name (Firestore has no JOINs).
    quiz = db.get_doc("quizzes", result.get("quiz_id"))
    student = db.get_doc("users", result.get("user_id"))
    result["quiz_title"] = quiz["title"] if quiz else "Deleted quiz"
    result["student_name"] = student["name"] if student else "Unknown"

    answers = db.query_where("answers", "result_id", result_id)
    total_questions = len(answers)
    attempted = sum(1 for a in answers if a.get("selected_answer"))
    correct = sum(1 for a in answers if a.get("is_correct"))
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
    results = db.query_where(
        "results", "user_id", uid, order_by="attempted_at", direction="DESC"
    )
    # Attach the quiz title to each result.
    for r in results:
        quiz = db.get_doc("quizzes", r.get("quiz_id"))
        r["quiz_title"] = quiz["title"] if quiz else "Deleted quiz"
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

        updates = {"name": name}
        if new_password:
            if len(new_password) < 6:
                flash("New password must be at least 6 characters.", "danger")
                return redirect(url_for("profile"))
            updates["password"] = generate_password_hash(new_password)

        db.update_doc("users", uid, updates)
        session["name"] = name
        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile"))

    user = db.get_doc("users", uid)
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

        user = db.find_one("users", "email", email)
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
        "students": db.count("users", "role", "student"),
        "quizzes": db.count("quizzes"),
        "questions": db.count("questions"),
        "attempts": db.count("results"),
    }
    recent = db.get_all("results", order_by="attempted_at", direction="DESC", limit=8)
    for r in recent:
        student = db.get_doc("users", r.get("user_id"))
        quiz = db.get_doc("quizzes", r.get("quiz_id"))
        r["student_name"] = student["name"] if student else "Unknown"
        r["quiz_title"] = quiz["title"] if quiz else "Deleted quiz"
    return render_template("admin/dashboard.html", stats=stats, recent=recent)


# ---------- Manage students ----------
@app.route("/admin/students")
@admin_required
def admin_students():
    students = db.query_where(
        "users", "role", "student", order_by="created_at", direction="DESC"
    )
    for s in students:
        s["attempts"] = db.count("results", "user_id", s["id"])
    return render_template("admin/students.html", students=students)


@app.route("/admin/students/delete/<student_id>", methods=["POST"])
@admin_required
def admin_delete_student(student_id):
    # Only delete if the target really is a student (never delete an admin).
    target = db.get_doc("users", student_id)
    if target and target.get("role") == "student":
        db.delete_doc("users", student_id)
        flash("Student deleted.", "info")
    else:
        flash("Student not found.", "warning")
    return redirect(url_for("admin_students"))


# ---------- Manage quizzes ----------
@app.route("/admin/quizzes")
@admin_required
def admin_quizzes():
    quizzes = db.get_all("quizzes", order_by="created_at", direction="DESC")
    for q in quizzes:
        _attach_question_count(q)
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

        db.add_doc("quizzes", {
            "title": title,
            "description": description,
            "category": category,
            "duration": int(duration or 0),
            "total_marks": int(total_marks or 0),
            "passing_marks": int(passing_marks or 0),
            "created_at": db.SERVER_TIMESTAMP,
        })
        flash("Quiz created. Now add some questions.", "success")
        return redirect(url_for("admin_quizzes"))

    # GET -> blank form (quiz=None means "add" mode)
    return render_template("admin/add_quiz.html", quiz=None)


@app.route("/admin/quizzes/edit/<quiz_id>", methods=["GET", "POST"])
@admin_required
def admin_edit_quiz(quiz_id):
    quiz = db.get_doc("quizzes", quiz_id)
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

        db.update_doc("quizzes", quiz_id, {
            "title": title,
            "description": description,
            "category": category,
            "duration": int(duration or 0),
            "total_marks": int(total_marks or 0),
            "passing_marks": int(passing_marks or 0),
        })
        flash("Quiz updated.", "success")
        return redirect(url_for("admin_quizzes"))

    # GET -> pre-filled form (quiz is not None means "edit" mode)
    return render_template("admin/add_quiz.html", quiz=quiz)


@app.route("/admin/quizzes/delete/<quiz_id>", methods=["POST"])
@admin_required
def admin_delete_quiz(quiz_id):
    """
    Firestore has no ON DELETE CASCADE, so we manually remove the
    quiz's questions, its results, and the answers of those results.
    """
    # Delete questions belonging to this quiz.
    for q in db.query_where("questions", "quiz_id", quiz_id):
        db.delete_doc("questions", q["id"])

    # Delete results (and their answers) belonging to this quiz.
    for r in db.query_where("results", "quiz_id", quiz_id):
        for a in db.query_where("answers", "result_id", r["id"]):
            db.delete_doc("answers", a["id"])
        db.delete_doc("results", r["id"])

    db.delete_doc("quizzes", quiz_id)
    flash("Quiz and all its questions/results were deleted.", "info")
    return redirect(url_for("admin_quizzes"))


# ---------- Manage questions ----------
@app.route("/admin/quizzes/<quiz_id>/questions")
@admin_required
def admin_questions(quiz_id):
    quiz = db.get_doc("quizzes", quiz_id)
    if not quiz:
        abort(404)
    questions = db.query_where("questions", "quiz_id", quiz_id,
                               order_by="created_at", direction="ASC")
    return render_template("admin/questions.html", quiz=quiz, questions=questions)


@app.route("/admin/quizzes/<quiz_id>/questions/add", methods=["POST"])
@admin_required
def admin_add_question(quiz_id):
    quiz = db.get_doc("quizzes", quiz_id)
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

    db.add_doc("questions", {
        "quiz_id": quiz_id,
        "question_text": text,
        "option_a": a,
        "option_b": b,
        "option_c": c,
        "option_d": d,
        "correct_answer": correct,
        "marks": int(marks or 1),
        "created_at": db.SERVER_TIMESTAMP,
    })
    flash("Question added.", "success")
    return redirect(url_for("admin_questions", quiz_id=quiz_id))


@app.route("/admin/questions/edit/<question_id>", methods=["POST"])
@admin_required
def admin_edit_question(question_id):
    question = db.get_doc("questions", question_id)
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

    db.update_doc("questions", question_id, {
        "question_text": text,
        "option_a": a,
        "option_b": b,
        "option_c": c,
        "option_d": d,
        "correct_answer": correct,
        "marks": int(marks or 1),
    })
    flash("Question updated.", "success")
    return redirect(url_for("admin_questions", quiz_id=question["quiz_id"]))


@app.route("/admin/questions/delete/<question_id>", methods=["POST"])
@admin_required
def admin_delete_question(question_id):
    question = db.get_doc("questions", question_id)
    if not question:
        abort(404)
    quiz_id = question["quiz_id"]
    db.delete_doc("questions", question_id)
    flash("Question deleted.", "info")
    return redirect(url_for("admin_questions", quiz_id=quiz_id))


# ---------- View / manage results ----------
@app.route("/admin/results")
@admin_required
def admin_results():
    results = db.get_all("results", order_by="attempted_at", direction="DESC")
    for r in results:
        student = db.get_doc("users", r.get("user_id"))
        quiz = db.get_doc("quizzes", r.get("quiz_id"))
        r["student_name"] = student["name"] if student else "Unknown"
        r["email"] = student["email"] if student else ""
        r["quiz_title"] = quiz["title"] if quiz else "Deleted quiz"
    return render_template("admin/results.html", results=results)


@app.route("/admin/results/delete/<result_id>", methods=["POST"])
@admin_required
def admin_delete_result(result_id):
    # Remove the result and its answer documents.
    for a in db.query_where("answers", "result_id", result_id):
        db.delete_doc("answers", a["id"])
    db.delete_doc("results", result_id)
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
