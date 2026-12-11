from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
import sqlite3
import os
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime


app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

app.secret_key = "CHANGE_THIS_SECRET_KEY"


DATABASE = "database.db"

UPLOAD_FOLDER = "materials"

ALLOWED_EXTENSIONS = {
    "pdf",
    "doc",
    "docx",
    "ppt",
    "pptx",
    "txt"
}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# -------------------------------------------------
# DATABASE CONNECTION
# -------------------------------------------------

def get_db():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    return conn


# -------------------------------------------------
# DATABASE INITIALIZATION
# -------------------------------------------------

def init_db():

    conn = get_db()

    conn.executescript("""

    CREATE TABLE IF NOT EXISTS students (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        full_name TEXT NOT NULL,

        student_id TEXT UNIQUE NOT NULL,

        email TEXT UNIQUE NOT NULL,

        phone TEXT,

        programme TEXT,

        username TEXT UNIQUE NOT NULL,

        password TEXT NOT NULL,

        created_at TEXT NOT NULL

    );


    CREATE TABLE IF NOT EXISTS admins (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        full_name TEXT NOT NULL,

        username TEXT UNIQUE NOT NULL,

        password TEXT NOT NULL,

        role TEXT

    );


    CREATE TABLE IF NOT EXISTS courses (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        course_code TEXT UNIQUE NOT NULL,

        course_name TEXT NOT NULL,

        description TEXT

    );


    CREATE TABLE IF NOT EXISTS attendance (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        student_id INTEGER NOT NULL,

        course_id INTEGER NOT NULL,

        date TEXT NOT NULL,

        time TEXT NOT NULL,

        status TEXT NOT NULL,

        UNIQUE(student_id, course_id, date)

    );


    CREATE TABLE IF NOT EXISTS materials (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        course_id INTEGER NOT NULL,

        title TEXT NOT NULL,

        description TEXT,

        file_path TEXT NOT NULL

    );


    CREATE TABLE IF NOT EXISTS quizzes (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        course_id INTEGER NOT NULL,

        title TEXT NOT NULL,

        duration INTEGER DEFAULT 30

    );


    CREATE TABLE IF NOT EXISTS questions (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        quiz_id INTEGER NOT NULL,

        question TEXT NOT NULL,

        option_a TEXT NOT NULL,

        option_b TEXT NOT NULL,

        option_c TEXT NOT NULL,

        option_d TEXT NOT NULL,

        correct_answer TEXT NOT NULL,

        marks INTEGER DEFAULT 1

    );


    CREATE TABLE IF NOT EXISTS results (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        student_id INTEGER NOT NULL,

        quiz_id INTEGER NOT NULL,

        score INTEGER NOT NULL,

        total INTEGER NOT NULL,

        percentage REAL NOT NULL,

        submitted_at TEXT NOT NULL

    );


    CREATE TABLE IF NOT EXISTS assessments (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        course_id INTEGER NOT NULL,

        title TEXT NOT NULL,

        assessment_type TEXT NOT NULL,

        total_marks INTEGER NOT NULL,

        deadline TEXT

    );


    CREATE TABLE IF NOT EXISTS assessment_submissions (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        assessment_id INTEGER NOT NULL,

        student_id INTEGER NOT NULL,

        answer TEXT,

        score REAL DEFAULT 0,

        submitted_at TEXT NOT NULL

    );

    """)


    # Default admin

    admin = conn.execute(
        "SELECT * FROM admins WHERE username = ?",
        ("admin",)
    ).fetchone()


    if not admin:

        conn.execute(
            """
            INSERT INTO admins
            (full_name, username, password, role)
            VALUES (?, ?, ?, ?)
            """,
            (
                "System Administrator",
                "admin",
                generate_password_hash("Admin@12345"),
                "Administrator"
            )
        )


    # Default courses

    courses = [

        (
            "AI101",
            "Artificial Intelligence",
            "Introduction to Artificial Intelligence."
        ),

        (
            "MN201",
            "Mobile Networks",
            "Mobile communication networks and technologies."
        ),

        (
            "CC301",
            "Cloud Computing",
            "Cloud services, virtualization and cloud technologies."
        ),

        (
            "MIS401",
            "Management Information Systems",
            "Information systems used in business management."
        ),

        (
            "SE501",
            "Software Engineering",
            "Software development methods and practices."
        )

    ]


    for course in courses:

        exists = conn.execute(
            "SELECT * FROM courses WHERE course_code = ?",
            (course[0],)
        ).fetchone()


        if not exists:

            conn.execute(
                """
                INSERT INTO courses
                (course_code, course_name, description)
                VALUES (?, ?, ?)
                """,
                course
            )


    conn.commit()

    conn.close()


# -------------------------------------------------
# AUTHORIZATION
# -------------------------------------------------

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "student_id" not in session:

            flash("Please login first.")

            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "admin_id" not in session:

            flash("Administrator login required.")

            return redirect(url_for("admin_login"))

        return function(*args, **kwargs)

    return wrapper


# -------------------------------------------------
# FILE VALIDATION
# -------------------------------------------------

def allowed_file(filename):

    return (
        "." in filename
        and
        filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# -------------------------------------------------
# HOME
# -------------------------------------------------

@app.route("/")
def index():

    return render_template("index.html")


# -------------------------------------------------
# STUDENT REGISTRATION
# -------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form["full_name"]

        student_id = request.form["student_id"]

        email = request.form["email"]

        phone = request.form["phone"]

        programme = request.form["programme"]

        username = request.form["username"]

        password = request.form["password"]


        hashed_password = generate_password_hash(password)


        conn = get_db()


        try:

            conn.execute(
                """
                INSERT INTO students
                (
                    full_name,
                    student_id,
                    email,
                    phone,
                    programme,
                    username,
                    password,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    full_name,
                    student_id,
                    email,
                    phone,
                    programme,
                    username,
                    hashed_password,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
            )

            conn.commit()

            flash("Account created successfully!")

            return redirect(url_for("login"))


        except sqlite3.IntegrityError:

            flash(
                "Student ID, email or username already exists."
            )


        finally:

            conn.close()


    return render_template("register.html")


# -------------------------------------------------
# STUDENT LOGIN
# -------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]

        password = request.form["password"]


        conn = get_db()

        student = conn.execute(
            "SELECT * FROM students WHERE username = ?",
            (username,)
        ).fetchone()

        conn.close()


        if student and check_password_hash(
            student["password"],
            password
        ):

            session["student_id"] = student["id"]

            return redirect(url_for("dashboard"))


        flash("Invalid username or password.")


    return render_template("login.html")


# -------------------------------------------------
# STUDENT DASHBOARD
# -------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    conn = get_db()


    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (session["student_id"],)
    ).fetchone()


    courses = conn.execute(
        "SELECT * FROM courses ORDER BY course_name"
    ).fetchall()


    assessments = conn.execute(
        """
        SELECT assessments.*, courses.course_name
        FROM assessments
        JOIN courses
        ON assessments.course_id = courses.id
        ORDER BY assessments.id DESC
        """
    ).fetchall()


    attendance_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE student_id = ?
        AND status = 'Present'
        """,
        (session["student_id"],)
    ).fetchone()[0]


    conn.close()


    return render_template(
        "dashboard.html",
        student=student,
        courses=courses,
        assessments=assessments,
        attendance_count=attendance_count
    )


# -------------------------------------------------
# COURSES
# -------------------------------------------------

@app.route("/courses")
@login_required
def courses():

    conn = get_db()

    courses = conn.execute(
        "SELECT * FROM courses ORDER BY course_name"
    ).fetchall()

    conn.close()

    return render_template(
        "courses.html",
        courses=courses
    )


# -------------------------------------------------
# MATERIALS
# -------------------------------------------------

@app.route("/materials")
@login_required
def materials():

    conn = get_db()

    materials = conn.execute(
        """
        SELECT materials.*, courses.course_name
        FROM materials
        JOIN courses
        ON materials.course_id = courses.id
        ORDER BY materials.id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "materials.html",
        materials=materials
    )


@app.route("/materials/download/<filename>")
@login_required
def download_material(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename,
        as_attachment=True
    )


# -------------------------------------------------
# ATTENDANCE
# -------------------------------------------------

@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance():

    conn = get_db()


    if request.method == "POST":

        course_id = request.form["course_id"]

        today = datetime.now().strftime("%Y-%m-%d")

        current_time = datetime.now().strftime("%H:%M:%S")


        try:

            conn.execute(
                """
                INSERT INTO attendance
                (
                    student_id,
                    course_id,
                    date,
                    time,
                    status
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session["student_id"],
                    course_id,
                    today,
                    current_time,
                    "Present"
                )
            )

            conn.commit()

            flash("Attendance marked successfully!")


        except sqlite3.IntegrityError:

            flash(
                "You have already marked attendance today."
            )


    courses = conn.execute(
        "SELECT * FROM courses"
    ).fetchall()


    attendance_records = conn.execute(
        """
        SELECT attendance.*, courses.course_name
        FROM attendance
        JOIN courses
        ON attendance.course_id = courses.id
        WHERE attendance.student_id = ?
        ORDER BY attendance.date DESC
        """,
        (session["student_id"],)
    ).fetchall()


    conn.close()


    return render_template(
        "attendance.html",
        courses=courses,
        attendance_records=attendance_records
    )


# -------------------------------------------------
# QUIZ LIST
# -------------------------------------------------

@app.route("/quiz")
@login_required
def quiz():

    conn = get_db()

    quizzes = conn.execute(
        """
        SELECT quizzes.*, courses.course_name
        FROM quizzes
        JOIN courses
        ON quizzes.course_id = courses.id
        ORDER BY quizzes.id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "quiz.html",
        quizzes=quizzes
    )


# -------------------------------------------------
# TAKE QUIZ
# -------------------------------------------------

@app.route("/quiz/<int:quiz_id>", methods=["GET", "POST"])
@login_required
def take_quiz(quiz_id):

    conn = get_db()


    quiz = conn.execute(
        "SELECT * FROM quizzes WHERE id = ?",
        (quiz_id,)
    ).fetchone()


    questions = conn.execute(
        """
        SELECT * FROM questions
        WHERE quiz_id = ?
        """,
        (quiz_id,)
    ).fetchall()


    if request.method == "POST":

        score = 0

        total = 0


        for question in questions:

            total += question["marks"]

            answer = request.form.get(
                f"question_{question['id']}"
            )


            if answer == question["correct_answer"]:

                score += question["marks"]


        percentage = 0

        if total > 0:

            percentage = (score / total) * 100


        conn.execute(
            """
            INSERT INTO results
            (
                student_id,
                quiz_id,
                score,
                total,
                percentage,
                submitted_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session["student_id"],
                quiz_id,
                score,
                total,
                percentage,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            )
        )


        conn.commit()

        conn.close()


        flash(
            f"Quiz submitted! Score: {score}/{total}"
        )

        return redirect(url_for("results"))


    conn.close()


    return render_template(
        "quiz.html",
        quiz=quiz,
        questions=questions
    )


# -------------------------------------------------
# RESULTS
# -------------------------------------------------

@app.route("/results")
@login_required
def results():

    conn = get_db()


    results = conn.execute(
        """
        SELECT results.*, quizzes.title
        FROM results
        JOIN quizzes
        ON results.quiz_id = quizzes.id
        WHERE results.student_id = ?
        ORDER BY results.id DESC
        """,
        (session["student_id"],)
    ).fetchall()


    assessments = conn.execute(
        """
        SELECT
            assessment_submissions.*,
            assessments.title,
            assessments.assessment_type,
            assessments.total_marks
        FROM assessment_submissions
        JOIN assessments
        ON assessment_submissions.assessment_id
        = assessments.id
        WHERE assessment_submissions.student_id = ?
        ORDER BY assessment_submissions.id DESC
        """,
        (session["student_id"],)
    ).fetchall()


    conn.close()


    return render_template(
        "results.html",
        results=results,
        assessments=assessments
    )


# -------------------------------------------------
# CHANGE PASSWORD
# -------------------------------------------------

@app.route(
    "/change-password",
    methods=["GET", "POST"]
)
@login_required
def change_password():

    if request.method == "POST":

        current_password = request.form[
            "current_password"
        ]

        new_password = request.form[
            "new_password"
        ]


        conn = get_db()


        student = conn.execute(
            "SELECT * FROM students WHERE id = ?",
            (session["student_id"],)
        ).fetchone()


        if not check_password_hash(
            student["password"],
            current_password
        ):

            flash("Current password is incorrect.")

            conn.close()

            return redirect(
                url_for("change_password")
            )


        new_hash = generate_password_hash(
            new_password
        )


        conn.execute(
            """
            UPDATE students
            SET password = ?
            WHERE id = ?
            """,
            (
                new_hash,
                session["student_id"]
            )
        )


        conn.commit()

        conn.close()


        flash("Password changed successfully!")

        return redirect(url_for("dashboard"))


    return render_template(
        "change_password.html"
    )


# -------------------------------------------------
# LOGOUT
# -------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("index"))


# =================================================
# ADMIN
# =================================================

@app.route(
    "/admin/login",
    methods=["GET", "POST"]
)
def admin_login():

    if request.method == "POST":

        username = request.form["username"]

        password = request.form["password"]


        conn = get_db()

        admin = conn.execute(
            "SELECT * FROM admins WHERE username = ?",
            (username,)
        ).fetchone()

        conn.close()


        if admin and check_password_hash(
            admin["password"],
            password
        ):

            session["admin_id"] = admin["id"]

            return redirect(
                url_for("admin_dashboard")
            )


        flash("Invalid administrator login.")


    return render_template(
        "admin_login.html"
    )


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():

    conn = get_db()


    students = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]


    courses = conn.execute(
        "SELECT COUNT(*) FROM courses"
    ).fetchone()[0]


    materials = conn.execute(
        "SELECT COUNT(*) FROM materials"
    ).fetchone()[0]


    assessments = conn.execute(
        "SELECT COUNT(*) FROM assessments"
    ).fetchone()[0]


    conn.close()


    return render_template(
        "admin_dashboard.html",
        students=students,
        courses=courses,
        materials=materials,
        assessments=assessments
    )


# -------------------------------------------------
# ADMIN STUDENTS
# -------------------------------------------------

@app.route("/admin/students")
@admin_required
def admin_students():

    conn = get_db()

    students = conn.execute(
        """
        SELECT * FROM students
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "admin_students.html",
        students=students
    )


# -------------------------------------------------
# ADMIN MATERIALS
# -------------------------------------------------

@app.route(
    "/admin/materials",
    methods=["GET", "POST"]
)
@admin_required
def admin_materials():

    conn = get_db()


    if request.method == "POST":

        course_id = request.form["course_id"]

        title = request.form["title"]

        description = request.form["description"]

        file = request.files.get("file")


        if not file or file.filename == "":

            flash("Please select a file.")

            conn.close()

            return redirect(
                url_for("admin_materials")
            )


        if not allowed_file(file.filename):

            flash("File type is not allowed.")

            conn.close()

            return redirect(
                url_for("admin_materials")
            )


        filename = secure_filename(
            file.filename
        )


        original_name = filename

        counter = 1


        while os.path.exists(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        ):

            name, extension = os.path.splitext(
                original_name
            )

            filename = (
                f"{name}_{counter}{extension}"
            )

            counter += 1


        file.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        )


        conn.execute(
            """
            INSERT INTO materials
            (
                course_id,
                title,
                description,
                file_path
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                course_id,
                title,
                description,
                filename
            )
        )


        conn.commit()

        flash("Material uploaded successfully!")


    courses = conn.execute(
        "SELECT * FROM courses"
    ).fetchall()


    materials = conn.execute(
        """
        SELECT materials.*, courses.course_name
        FROM materials
        JOIN courses
        ON materials.course_id = courses.id
        ORDER BY materials.id DESC
        """
    ).fetchall()


    conn.close()


    return render_template(
        "admin_materials.html",
        courses=courses,
        materials=materials
    )


# -------------------------------------------------
# ADMIN ASSESSMENTS
# -------------------------------------------------

@app.route(
    "/admin/assessments",
    methods=["GET", "POST"]
)
@admin_required
def admin_assessments():

    conn = get_db()


    if request.method == "POST":

        course_id = request.form["course_id"]

        title = request.form["title"]

        assessment_type = request.form[
            "assessment_type"
        ]

        total_marks = request.form[
            "total_marks"
        ]

        deadline = request.form[
            "deadline"
        ]


        conn.execute(
            """
            INSERT INTO assessments
            (
                course_id,
                title,
                assessment_type,
                total_marks,
                deadline
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                course_id,
                title,
                assessment_type,
                total_marks,
                deadline
            )
        )


        conn.commit()

        flash("Assessment created successfully!")


    courses = conn.execute(
        "SELECT * FROM courses"
    ).fetchall()


    assessments = conn.execute(
        """
        SELECT assessments.*, courses.course_name
        FROM assessments
        JOIN courses
        ON assessments.course_id = courses.id
        ORDER BY assessments.id DESC
        """
    ).fetchall()


    conn.close()


    return render_template(
        "admin_assessments.html",
        courses=courses,
        assessments=assessments
    )


# -------------------------------------------------
# STUDENT ASSESSMENT SUBMISSION
# -------------------------------------------------

@app.route(
    "/assessment/<int:assessment_id>",
    methods=["GET", "POST"]
)
@login_required
def submit_assessment(assessment_id):

    conn = get_db()


    assessment = conn.execute(
        """
        SELECT assessments.*, courses.course_name
        FROM assessments
        JOIN courses
        ON assessments.course_id = courses.id
        WHERE assessments.id = ?
        """,
        (assessment_id,)
    ).fetchone()


    if request.method == "POST":

        answer = request.form["answer"]


        conn.execute(
            """
            INSERT INTO assessment_submissions
            (
                assessment_id,
                student_id,
                answer,
                score,
                submitted_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                assessment_id,
                session["student_id"],
                answer,
                0,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            )
        )


        conn.commit()

        conn.close()


        flash(
            "Assessment submitted successfully!"
        )

        return redirect(
            url_for("results")
        )


    conn.close()


    return render_template(
        "assessment.html",
        assessment=assessment
    )


# -------------------------------------------------
# ADMIN RESULTS
# -------------------------------------------------

@app.route("/admin/results")
@admin_required
def admin_results():

    conn = get_db()


    results = conn.execute(
        """
        SELECT
            assessment_submissions.*,
            students.full_name,
            students.student_id,
            assessments.title,
            assessments.assessment_type,
            assessments.total_marks
        FROM assessment_submissions
        JOIN students
        ON assessment_submissions.student_id
        = students.id
        JOIN assessments
        ON assessment_submissions.assessment_id
        = assessments.id
        ORDER BY assessment_submissions.id DESC
        """
    ).fetchall()


    conn.close()


    return render_template(
        "admin_results.html",
        results=results
    )


# -------------------------------------------------
# ADMIN LOGOUT
# -------------------------------------------------

@app.route("/admin/logout")
def admin_logout():

    session.pop("admin_id", None)

    return redirect(
        url_for("admin_login")
    )


# -------------------------------------------------
# RUN APPLICATION
# -------------------------------------------------

if __name__ == "__main__":

    init_db()

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )