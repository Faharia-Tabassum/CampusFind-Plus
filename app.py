from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
import sqlite3
import os
from pathlib import Path
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "lost_found.db"
app = Flask(__name__)
app.secret_key = "change-this-secret-key-before-deployment"
# Image Upload Configuration
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Lost', 'Found')),
                location TEXT NOT NULL,
                item_date TEXT NOT NULL,
                contact_name TEXT NOT NULL,
                contact_email TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
                # Add image column if it does not exist
        columns = [
            row["name"]
            for row in db.execute("PRAGMA table_info(items)").fetchall()
        ]

        if "image" not in columns:
            db.execute("ALTER TABLE items ADD COLUMN image TEXT")
        db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        
                # Students Table
        db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                student_id TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        db.execute("""
            CREATE TABLE IF NOT EXISTS teachers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                designation TEXT NOT NULL,
                department TEXT NOT NULL,
                building TEXT NOT NULL,
                room TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS offices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                office_name TEXT NOT NULL,
                category TEXT NOT NULL,
                department TEXT,
                building TEXT NOT NULL,
                floor TEXT NOT NULL,
                room TEXT NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Add image column to offices table
        office_columns = [
            row["name"]
            for row in db.execute("PRAGMA table_info(offices)").fetchall()
        ]

        if "image" not in office_columns:
            db.execute("ALTER TABLE offices ADD COLUMN image TEXT")
                    # Facilities Table
                # Facilities Table
        db.execute("""
            CREATE TABLE IF NOT EXISTS facilities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                facility_name TEXT NOT NULL,
                category TEXT NOT NULL,
                campus TEXT DEFAULT 'Male Campus',
                location_type TEXT DEFAULT 'Inside Building',
                building TEXT NOT NULL,
                floor TEXT,
                room TEXT,
                description TEXT,
                opening_hours TEXT,
                contact_info TEXT,
                image TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Add new columns to existing facilities table
        facility_columns = [
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(facilities)"
            ).fetchall()
        ]

        if "campus" not in facility_columns:
            db.execute(
                "ALTER TABLE facilities ADD COLUMN campus TEXT DEFAULT 'Male Campus'"
            )

        if "location_type" not in facility_columns:
            db.execute(
                "ALTER TABLE facilities ADD COLUMN location_type TEXT DEFAULT 'Inside Building'"
            )
        # Facility Suggestions Table
        db.execute("""
            CREATE TABLE IF NOT EXISTS facility_suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                facility_name TEXT NOT NULL,
                category TEXT NOT NULL,
                building TEXT NOT NULL,
                floor TEXT,
                room TEXT,
                description TEXT,
                student_name TEXT NOT NULL,
                student_email TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Demo admin account. Change the password after first login.
        existing = db.execute("SELECT id FROM admins WHERE username = ?", ("admin",)).fetchone()
        if not existing:
            db.execute(
                "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                ("admin", generate_password_hash("admin123"))
            )

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please log in as an administrator first.", "warning")
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

def student_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("student_id"):
            flash("Please log in as a student first.", "warning")
            return redirect(url_for("student_login"))
        return fn(*args, **kwargs)
    return wrapper
    
@app.route("/")
def index():
    return render_template("index.html")
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()
    sql = "SELECT * FROM items WHERE 1=1"
    params = []
    if q:
        sql += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
        term = f"%{q}%"
        params.extend([term, term, term])
    if category:
        sql += " AND category = ?"
        params.append(category)
    if status in ("Lost", "Found"):
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY created_at DESC"
    with get_db() as db:
        items = db.execute(sql, params).fetchall()
        categories = [row["category"] for row in db.execute(
            "SELECT DISTINCT category FROM items ORDER BY category"
        ).fetchall()]
    return render_template("index.html", items=items, q=q, category=category,
                           status=status, categories=categories)
                           

@app.route("/lost-found")
@student_required
def lost_found():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()

    sql = "SELECT * FROM items WHERE 1=1"
    params = []

    if q:
        sql += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
        term = f"%{q}%"
        params.extend([term, term, term])

    if category:
        sql += " AND category = ?"
        params.append(category)

    if status in ("Lost", "Found"):
        sql += " AND status = ?"
        params.append(status)

    sql += " ORDER BY created_at DESC"

    with get_db() as db:
        items = db.execute(sql, params).fetchall()
        categories = [
            row["category"]
            for row in db.execute(
                "SELECT DISTINCT category FROM items ORDER BY category"
            ).fetchall()
        ]

    return render_template(
        "lost_found.html",
        items=items,
        q=q,
        category=category,
        status=status,
        categories=categories
    )


@app.route("/teachers")
@student_required
def teacher_directory():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()

    sql = "SELECT * FROM teachers WHERE 1=1"
    params = []

    if q:
        sql += " AND (full_name LIKE ? OR designation LIKE ? OR department LIKE ? OR room LIKE ? OR building LIKE ?)"
        term = f"%{q}%"
        params.extend([term, term, term, term, term])

    if department:
        sql += " AND department = ?"
        params.append(department)

    sql += " ORDER BY full_name"

    with get_db() as db:
        teachers = db.execute(sql, params).fetchall()

        departments = db.execute(
            "SELECT DISTINCT department FROM teachers ORDER BY department"
        ).fetchall()

    return render_template(
        "teachers.html",
        teachers=teachers,
        departments=departments,
        q=q,
        department=department
    )
    
    
@app.route("/offices")
@student_required
def office_directory():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    sql = "SELECT * FROM offices WHERE 1=1"
    params = []

    if q:
        sql += """ AND (
            office_name LIKE ? OR
            category LIKE ? OR
            department LIKE ? OR
            building LIKE ? OR
            floor LIKE ? OR
            room LIKE ?
        )"""
        term = f"%{q}%"
        params.extend([term, term, term, term, term, term])

    if category:
        sql += " AND category = ?"
        params.append(category)

    sql += " ORDER BY office_name"

    with get_db() as db:
        offices = db.execute(sql, params).fetchall()
        categories = db.execute(
            "SELECT DISTINCT category FROM offices ORDER BY category"
        ).fetchall()

    return render_template(
        "offices.html",
        offices=offices,
        categories=categories,
        q=q,
        category=category
    )



@app.route("/report", methods=["GET", "POST"])
@student_required
def report_item():
    if request.method == "POST":
        fields = [
            "title", "description", "category", "status",
            "location", "item_date", "contact_name", "contact_email"
        ]

        data = {
            field: request.form.get(field, "").strip()
            for field in fields
        }

        # Description is optional
        required_fields = [
            "title", "category", "status", "location",
            "item_date", "contact_name", "contact_email"
        ]

        if not all(data[field] for field in required_fields):
            flash("Please complete all required fields.", "danger")
            return render_template("report.html", data=data)

        if data["status"] not in ("Lost", "Found"):
            abort(400)

        # Get uploaded image
        image_file = request.files.get("image")
        image_filename = None

        if image_file and image_file.filename:
            if not allowed_file(image_file.filename):
                flash("Only JPG, JPEG, PNG and WEBP images are allowed.", "danger")
                return render_template("report.html", data=data)

            image_filename = (
                os.urandom(8).hex() + "_" +
                secure_filename(image_file.filename)
            )

            UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
            image_file.save(str(UPLOAD_FOLDER / image_filename))

        with get_db() as db:
            db.execute("""
                INSERT INTO items
                (title, description, category, status, location, item_date,
                 contact_name, contact_email, image)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, tuple(data[field] for field in fields) + (image_filename,))

        flash("Your report has been submitted successfully.", "success")
        return redirect(url_for("index"))

    return render_template("report.html", data={})

@app.route("/item/<int:item_id>")
@student_required
def item_detail(item_id):
    with get_db() as db:
        item = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    return render_template("detail.html", item=item)

@app.route("/student/register", methods=["GET", "POST"])
def student_register():

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        student_id = request.form.get("student_id", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([full_name, student_id, email, password, confirm_password]):
            flash("Please fill in all fields.", "danger")

        elif password != confirm_password:
            flash("Passwords do not match.", "danger")

        elif len(password) < 8:
            flash("Password must be at least 8 characters long.", "danger")

        else:
            with get_db() as db:
                existing = db.execute(
                    "SELECT id FROM students WHERE student_id = ? OR email = ?",
                    (student_id, email)
                ).fetchone()

                if existing:
                    flash("Student ID or email already registered.", "danger")
                else:
                    db.execute(
                        """
                        INSERT INTO students
                        (full_name, student_id, email, password_hash)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            full_name,
                            student_id,
                            email,
                            generate_password_hash(password)
                        )
                    )
                    flash("Registration successful! Please log in.", "success")
                    return redirect(url_for("student_login"))

    return render_template("student_register.html")
  

@app.route("/student/login", methods=["GET", "POST"])
def student_login():

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        with get_db() as db:
            student = db.execute(
                "SELECT * FROM students WHERE email = ?",
                (email,)
            ).fetchone()

        if student and check_password_hash(student["password_hash"], password):
            session.clear()
            session["student_id"] = student["id"]
            session["student_name"] = student["full_name"]

            flash("Welcome to CampusFind+!", "success")
            return redirect(url_for("index"))

        flash("Invalid email or password.", "danger")

    return render_template("student_login.html")


  
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as db:
            admin = db.execute(
                "SELECT * FROM admins WHERE username = ?",
                (username,)
            ).fetchone()

        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]

            flash("Welcome to the admin dashboard.", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("admin_login.html")

@app.route("/admin")
@admin_required
def admin_dashboard():
    with get_db() as db:
        items = db.execute("SELECT * FROM items ORDER BY created_at DESC").fetchall()
    return render_template("admin.html", items=items)


@app.route("/admin/lost-found")
@admin_required
def manage_lost_found():

    with get_db() as db:
        items = db.execute(
            "SELECT * FROM items ORDER BY created_at DESC"
        ).fetchall()

    return render_template(
        "admin_lost_found.html",
        items=items
    )

@app.route("/admin/edit/<int:item_id>", methods=["GET", "POST"])
@admin_required
def edit_item(item_id):
    with get_db() as db:
        item = db.execute(
            "SELECT * FROM items WHERE id = ?", (item_id,)
        ).fetchone()

        if item is None:
            abort(404)

        if request.method == "POST":
            fields = [
                "title", "description", "category", "status",
                "location", "item_date", "contact_name", "contact_email"
            ]

            data = {
                field: request.form.get(field, "").strip()
                for field in fields
            }

            required_fields = [
                "title", "category", "status", "location",
                "item_date", "contact_name", "contact_email"
            ]

            if not all(data[field] for field in required_fields):
                flash("Please complete all required fields.", "danger")
                return render_template(
                    "edit_item.html", item=item, data=data
                )

            if data["status"] not in ("Lost", "Found"):
                abort(400)

            image_filename = item["image"]
            image_file = request.files.get("image")

            if image_file and image_file.filename:
                if not allowed_file(image_file.filename):
                    flash("Only JPG, JPEG, PNG and WEBP images are allowed.", "danger")
                    return render_template(
                        "edit_item.html", item=item, data=data
                    )

                image_filename = (
                    os.urandom(8).hex() + "_" +
                    secure_filename(image_file.filename)
                )

                UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
                image_file.save(str(UPLOAD_FOLDER / image_filename))

            db.execute("""
                UPDATE items
                SET title = ?, description = ?, category = ?,
                    status = ?, location = ?, item_date = ?,
                    contact_name = ?, contact_email = ?, image = ?
                WHERE id = ?
            """, tuple(data[field] for field in fields) +
                 (image_filename, item_id))

            flash("Post updated successfully.", "success")
            return redirect(url_for("admin_dashboard"))

    return render_template(
        "edit_item.html", item=item, data=dict(item)
    )
    
@app.route("/admin/delete/<int:item_id>", methods=["POST"])
@admin_required
def delete_item(item_id):
    with get_db() as db:
        item = db.execute(
            "SELECT * FROM items WHERE id = ?", (item_id,)
        ).fetchone()

        if item is None:
            abort(404)

        db.execute(
            "DELETE FROM items WHERE id = ?", (item_id,)
        )

    if item["image"]:
        image_path = UPLOAD_FOLDER / item["image"]

        if image_path.exists():
            image_path.unlink()

    flash("The post has been deleted.", "success")
    return redirect(url_for("admin_dashboard"))



@app.route("/admin/teachers")
@admin_required
def manage_teachers():
    with get_db() as db:
        teachers = db.execute(
            "SELECT * FROM teachers ORDER BY full_name"
        ).fetchall()

    return render_template("admin_teachers.html", teachers=teachers)


@app.route("/admin/teachers/add", methods=["GET", "POST"])
@admin_required
def add_teacher():
    if request.method == "POST":
        fields = [
            "full_name", "designation", "department",
            "building", "room", "email", "phone"
        ]

        data = {
            field: request.form.get(field, "").strip()
            for field in fields
        }

        if not all(data[field] for field in fields[:5]):
            flash("Please complete all required fields.", "danger")
            return render_template("add_teacher.html", data=data)

        with get_db() as db:
            db.execute("""
                INSERT INTO teachers
                (full_name, designation, department, building, room, email, phone)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, tuple(data[field] for field in fields))

        flash("Teacher added successfully.", "success")
        return redirect(url_for("manage_teachers"))

    return render_template("add_teacher.html", data={})

@app.route("/admin/teachers/edit/<int:teacher_id>", methods=["GET", "POST"])
@admin_required
def edit_teacher(teacher_id):
    with get_db() as db:
        teacher = db.execute(
            "SELECT * FROM teachers WHERE id = ?",
            (teacher_id,)
        ).fetchone()

        if teacher is None:
            abort(404)

        if request.method == "POST":
            fields = [
                "full_name", "designation", "department",
                "building", "room", "email", "phone"
            ]

            data = {
                field: request.form.get(field, "").strip()
                for field in fields
            }

            if not all(data[field] for field in fields[:5]):
                flash("Please complete all required fields.", "danger")
                return render_template(
                    "edit_teacher.html", data=data
                )

            db.execute("""
                UPDATE teachers
                SET full_name = ?, designation = ?, department = ?,
                    building = ?, room = ?, email = ?, phone = ?
                WHERE id = ?
            """, tuple(data[field] for field in fields) + (teacher_id,))

            flash("Teacher updated successfully.", "success")
            return redirect(url_for("manage_teachers"))

    return render_template(
        "edit_teacher.html",
        data=dict(teacher)
    )

@app.route("/admin/teachers/delete/<int:teacher_id>", methods=["POST"])
@admin_required
def delete_teacher(teacher_id):
    with get_db() as db:
        db.execute(
            "DELETE FROM teachers WHERE id = ?",
            (teacher_id,)
        )

    flash("Teacher deleted successfully.", "success")
    return redirect(url_for("manage_teachers"))

@app.route("/admin/offices")
@admin_required
def manage_offices():
    with get_db() as db:
        offices = db.execute(
            "SELECT * FROM offices ORDER BY office_name"
        ).fetchall()
        print("OFFICES FOUND:", [dict(office) for office in offices])

    return render_template("admin_offices.html", offices=offices)


@app.route("/admin/offices/add", methods=["GET", "POST"])
@admin_required

def add_office():
    if request.method == "POST":
        fields = [
            "office_name", "category", "department",
            "building", "floor", "room", "description"
        ]

        data = {
            field: request.form.get(field, "").strip()
            for field in fields
        }

        if not all(data[field] for field in fields[:2]) or not all(
            data[field] for field in ["building", "floor", "room"]
        ):
            flash("Please complete all required fields.", "danger")
            return render_template("add_office.html", data=data)

        # Get uploaded office image
        image_file = request.files.get("image")
        image_filename = None

        if image_file and image_file.filename:
            if not allowed_file(image_file.filename):
                flash("Only JPG, JPEG, PNG and WEBP images are allowed.", "danger")
                return render_template("add_office.html", data=data)

            image_filename = (
                os.urandom(8).hex() + "_" +
                secure_filename(image_file.filename)
            )

            UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
            image_file.save(str(UPLOAD_FOLDER / image_filename))

        with get_db() as db:
            db.execute("""
                INSERT INTO offices
                (office_name, category, department, building,
                 floor, room, description, image)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, tuple(data[field] for field in fields) + (image_filename,))

        flash("Office added successfully.", "success")
        return redirect(url_for("manage_offices"))

    return render_template("add_office.html", data={})

@app.route("/admin/facilities/add", methods=["GET", "POST"])
@admin_required
def add_facility():
    if request.method == "POST":

        fields = [
            "facility_name", "category", "campus",
            "location_type", "building", "floor",
            "room", "description", "opening_hours",
            "contact_info"
        ]

        data = {
            field: request.form.get(field, "").strip()
            for field in fields
        }

        # Default values for fields removed from the form
        data["location_type"] = "Inside Building"
        data["building"] = ""
        data["floor"] = ""
        data["room"] = ""

        # Only these three fields are required
        if not all(data[field] for field in [
            "facility_name", "category", "campus"
        ]):
            flash("Please complete all required fields.", "danger")
            return render_template("add_facility.html", data=data)

        image_file = request.files.get("image")
        image_filename = None

        if image_file and image_file.filename:
            if not allowed_file(image_file.filename):
                flash("Only JPG, JPEG, PNG and WEBP images are allowed.", "danger")
                return render_template("add_facility.html", data=data)

            image_filename = (
                os.urandom(8).hex() + "_" +
                secure_filename(image_file.filename)
            )

            UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
            image_file.save(str(UPLOAD_FOLDER / image_filename))

        with get_db() as db:
            db.execute("""
                INSERT INTO facilities
                (facility_name, category, campus, location_type,
                 building, floor, room, description,
                 opening_hours, contact_info, image)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, tuple(data[field] for field in fields) + (image_filename,))

        flash("Facility added successfully.", "success")
        return redirect(url_for("manage_facilities"))

    return render_template("add_facility.html", data={})



@app.route("/facilities")
@student_required
def facilities_directory():
    with get_db() as db:
        facilities = db.execute(
            "SELECT * FROM facilities ORDER BY facility_name"
        ).fetchall()

        feedbacks = db.execute("""
            SELECT *
            FROM facility_feedback
            ORDER BY created_at DESC
        """).fetchall()

    return render_template(
        "facilities.html",
        facilities=facilities,
        feedbacks=feedbacks
    )
    
@app.route("/facilities/feedback", methods=["GET", "POST"])
@student_required
def facility_feedback():
    with get_db() as db:

        if request.method == "POST":
            facility_id = request.form.get("facility_id", "").strip()
            student_name = request.form.get("student_name", "").strip()
            student_email = request.form.get("student_email", "").strip()
            feedback_type = request.form.get("feedback_type", "").strip()
            message = request.form.get("message", "").strip()

            if not all([
                facility_id,
                student_name,
                student_email,
                feedback_type,
                message
            ]):
                flash("Please complete all required fields.", "danger")
                return redirect(url_for("facility_feedback"))

            facility = db.execute(
                "SELECT id FROM facilities WHERE id = ?",
                (facility_id,)
            ).fetchone()

            if facility is None:
                flash("Please select a valid facility.", "danger")
                return redirect(url_for("facility_feedback"))

            db.execute("""
                INSERT INTO facility_feedback
                (facility_id, student_name, student_email,
                 feedback_type, message)
                VALUES (?, ?, ?, ?, ?)
            """, (
                facility_id,
                student_name,
                student_email,
                feedback_type,
                message
            ))

            flash("Your feedback has been submitted successfully!", "success")
            return redirect(url_for("facilities_directory"))

        facilities = db.execute(
            "SELECT id, facility_name FROM facilities ORDER BY facility_name"
        ).fetchall()

    return render_template(
        "facility_feedback.html",
        facilities=facilities
    )


@app.route("/facilities/suggest", methods=["GET", "POST"])
@student_required
def suggest_facility():

    if request.method == "POST":

        facility_name = request.form.get("facility_name", "").strip()
        category = request.form.get("category", "").strip()
        building = request.form.get("building", "").strip()
        floor = request.form.get("floor", "").strip()
        room = request.form.get("room", "").strip()
        description = request.form.get("description", "").strip()
        student_name = request.form.get("student_name", "").strip()
        student_email = request.form.get("student_email", "").strip()

        if not all([
            facility_name,
            category,
            building,
            student_name,
            student_email
        ]):
            flash("Please complete all required fields.", "danger")
            return redirect(url_for("suggest_facility"))

        with get_db() as db:
            db.execute("""
                INSERT INTO facility_suggestions
                (facility_name, category, building, floor, room,
                 description, student_name, student_email)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                facility_name, category, building, floor,
                room, description, student_name, student_email
            ))

        flash("Your facility suggestion has been submitted!", "success")
        return redirect(url_for("facilities_directory"))

    return render_template("suggest_facility.html")


@app.route("/admin/facility-feedback")
@admin_required
def manage_facility_feedback():

    with get_db() as db:
        feedbacks = db.execute("""
            SELECT
                facility_feedback.*,
                facilities.facility_name
            FROM facility_feedback
            LEFT JOIN facilities
            ON facility_feedback.facility_id = facilities.id
            ORDER BY facility_feedback.created_at DESC
        """).fetchall()

    return render_template(
        "admin_facility_feedback.html",
        feedbacks=feedbacks
    )

@app.route("/admin/facility-suggestions")
@admin_required
def manage_facility_suggestions():

    with get_db() as db:
        suggestions = db.execute("""
            SELECT * FROM facility_suggestions
            ORDER BY created_at DESC
        """).fetchall()

    return render_template(
        "admin_facility_suggestions.html",
        suggestions=suggestions
    )

@app.route("/admin/facility-suggestions/<int:suggestion_id>/approve", methods=["POST"])
@admin_required
def approve_facility_suggestion(suggestion_id):

    with get_db() as db:
        suggestion = db.execute(
            "SELECT * FROM facility_suggestions WHERE id = ?",
            (suggestion_id,)
        ).fetchone()

        if suggestion is None:
            flash("Suggestion not found.", "danger")
            return redirect(url_for("manage_facility_suggestions"))

        if suggestion["status"] != "Pending":
            flash("This suggestion has already been reviewed.", "warning")
            return redirect(url_for("manage_facility_suggestions"))

        db.execute("""
            INSERT INTO facilities
            (facility_name, category, building, floor, room, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            suggestion["facility_name"],
            suggestion["category"],
            suggestion["building"],
            suggestion["floor"] or "",
            suggestion["room"] or "",
            suggestion["description"] or ""
        ))

        db.execute("""
            UPDATE facility_suggestions
            SET status = 'Approved'
            WHERE id = ?
        """, (suggestion_id,))

    flash("Facility suggestion approved successfully!", "success")
    return redirect(url_for("manage_facility_suggestions"))


@app.route("/admin/facility-suggestions/<int:suggestion_id>/reject", methods=["POST"])
@admin_required
def reject_facility_suggestion(suggestion_id):

    with get_db() as db:
        result = db.execute("""
            UPDATE facility_suggestions
            SET status = 'Rejected'
            WHERE id = ? AND status = 'Pending'
        """, (suggestion_id,))

        if result.rowcount == 0:
            flash("Suggestion not found or already reviewed.", "warning")
        else:
            flash("Facility suggestion rejected.", "success")

    return redirect(url_for("manage_facility_suggestions"))


@app.route("/admin/facilities")
@admin_required
def manage_facilities():
    with get_db() as db:
        facilities = db.execute(
            "SELECT * FROM facilities ORDER BY facility_name"
        ).fetchall()

    return render_template(
        "admin_facilities.html",
        facilities=facilities
    )


@app.route("/admin/facilities/edit/<int:facility_id>", methods=["GET", "POST"])
@admin_required
def edit_facility(facility_id):
    with get_db() as db:
        facility = db.execute(
            "SELECT * FROM facilities WHERE id = ?",
            (facility_id,)
        ).fetchone()

        if facility is None:
            abort(404)

        if request.method == "POST":
            fields = [
                "facility_name", "category", "campus",
                "location_type", "opening_hours",
                "contact_info", "description"
            ]

            data = {
                field: request.form.get(field, "").strip()
                for field in fields
            }

            if not all(data[field] for field in [
                "facility_name", "category",
                "campus", "location_type"
            ]):
                flash("Please complete all required fields.", "danger")
                return render_template(
                    "edit_facility.html",
                    facility=facility,
                    data=data
                )

            image_filename = facility["image"]
            image_file = request.files.get("image")

            if image_file and image_file.filename:
                if not allowed_file(image_file.filename):
                    flash("Invalid image format.", "danger")
                    return render_template(
                        "edit_facility.html",
                        facility=facility,
                        data=data
                    )

                image_filename = (
                    os.urandom(8).hex() + "_" +
                    secure_filename(image_file.filename)
                )

                UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
                image_file.save(str(UPLOAD_FOLDER / image_filename))

            db.execute("""
                UPDATE facilities
                SET facility_name = ?,
                    category = ?,
                    campus = ?,
                    location_type = ?,
                    opening_hours = ?,
                    contact_info = ?,
                    description = ?,
                    image = ?
                WHERE id = ?
            """, (
                data["facility_name"],
                data["category"],
                data["campus"],
                data["location_type"],
                data["opening_hours"],
                data["contact_info"],
                data["description"],
                image_filename,
                facility_id
            ))

            flash("Facility updated successfully.", "success")
            return redirect(url_for("manage_facilities"))

    return render_template(
        "edit_facility.html",
        facility=facility,
        data=dict(facility)
    )


@app.route("/admin/facilities/delete/<int:facility_id>", methods=["POST"])
@admin_required
def delete_facility(facility_id):
    with get_db() as db:
        facility = db.execute(
            "SELECT * FROM facilities WHERE id = ?",
            (facility_id,)
        ).fetchone()

        if facility is None:
            abort(404)

        db.execute(
            "DELETE FROM facilities WHERE id = ?",
            (facility_id,)
        )

    if facility["image"]:
        image_path = UPLOAD_FOLDER / facility["image"]

        if image_path.exists():
            image_path.unlink()

    flash("Facility deleted successfully.", "success")
    return redirect(url_for("manage_facilities"))

@app.route("/admin/offices/edit/<int:office_id>", methods=["GET", "POST"])
@admin_required
def edit_office(office_id):
    with get_db() as db:
        office = db.execute(
            "SELECT * FROM offices WHERE id = ?",
            (office_id,)
        ).fetchone()

        if office is None:
            abort(404)

        if request.method == "POST":
            fields = [
                "office_name", "category", "department",
                "building", "floor", "room", "description"
            ]

            data = {
                field: request.form.get(field, "").strip()
                for field in fields
            }

            if not all(data[field] for field in fields[:2]) or not all(
                data[field] for field in ["building", "floor", "room"]
            ):
                flash("Please complete all required fields.", "danger")
                return render_template(
                    "edit_office.html", data=data, office=office
                )

            image_file = request.files.get("image")
            image_filename = office["image"]

            if image_file and image_file.filename:
                if not allowed_file(image_file.filename):
                    flash("Only JPG, JPEG, PNG and WEBP images are allowed.", "danger")
                    return render_template(
                        "edit_office.html", data=data, office=office
                    )

                image_filename = (
                    os.urandom(8).hex() + "_" +
                    secure_filename(image_file.filename)
                )

                UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
                image_file.save(str(UPLOAD_FOLDER / image_filename))

            db.execute("""
                UPDATE offices
                SET office_name = ?, category = ?, department = ?,
                    building = ?, floor = ?, room = ?, description = ?,
                    image = ?
                WHERE id = ?
            """, tuple(data[field] for field in fields) +
                 (image_filename, office_id))

            flash("Office updated successfully.", "success")
            return redirect(url_for("manage_offices"))

    return render_template(
        "edit_office.html",
        data=dict(office),
        office=office
    )

@app.route("/admin/offices/delete/<int:office_id>", methods=["POST"])
@admin_required
def delete_office(office_id):
    with get_db() as db:
        db.execute(
            "DELETE FROM offices WHERE id = ?",
            (office_id,)
        )

    flash("Office deleted successfully.", "success")
    return redirect(url_for("manage_offices"))
@app.route("/student/logout")
def student_logout():
    session.pop("student_id", None)
    session.pop("student_name", None)

    flash("You have been logged out successfully.", "success")
    return redirect(url_for("index"))
    
@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))

@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404

init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
