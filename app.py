from flask import (
    Flask, render_template, request, redirect,
    url_for, send_from_directory, session
)
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
import psycopg2
import os
import uuid
import joblib
import hmac

app = Flask(__name__)

# Security Configuration
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "civicconnect-development-secret-key"
)
# AI Model Loading
model = joblib.load("civic_model.pkl")
vectorizer = joblib.load("civic_vectorizer.pkl")


# Photo Upload Configuration
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Admin Login Protection
def admin_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return route_function(*args, **kwargs)
    return wrapper


# Officer Login Protection
def officer_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if not session.get("officer_id"):
            return redirect(url_for("officer_login"))
        return route_function(*args, **kwargs)
    return wrapper


# Citizen Login Protection
def citizen_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if not session.get("citizen_id"):
            return redirect(url_for("citizen_login"))
        return route_function(*args, **kwargs)
    return wrapper


# Database Connection
def get_db_connection():
    database_url = os.environ.get("DATABASE_URL")

    if database_url:
        conn = psycopg2.connect(
            database_url,
            sslmode="require"
        )
    else:
        conn = psycopg2.connect(
            host="localhost",
            database="civicconnect_db",
            user="postgres",
            password=os.environ["DB_PASSWORD"],
            port="5432"
        )

    return conn

# Citizen Registration
@app.route("/register", methods=["GET", "POST"])
def citizen_register():
    if session.get("citizen_id"):
        return redirect(url_for("citizen_dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([full_name, email, username, password, confirm_password]):
            return render_template("register.html", error="All fields are required")

        if password != confirm_password:
            return render_template("register.html", error="Passwords do not match")

        if len(password) < 8:
            return render_template("register.html", error="Password must contain at least 8 characters")

        password_hash = generate_password_hash(password)
        conn = get_db_connection()
        cur = conn.cursor()

        try:
            cur.execute(
                """
                INSERT INTO citizens (full_name, email, username, password_hash)
                VALUES (%s, %s, %s, %s)
                """,
                (full_name, email, username, password_hash)
            )
            conn.commit()
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return render_template(
                "register.html",
                error="That email or username is already registered"
            )
        finally:
            cur.close()
            conn.close()

        return render_template(
            "register.html",
            success="Registration successful! Please log in."
        )

    return render_template("register.html")


# Citizen Login
@app.route("/login", methods=["GET", "POST"])
def citizen_login():
    if session.get("citizen_id"):
        return redirect(url_for("citizen_dashboard"))

    if request.method == "POST":
        username_or_email = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db_connection()
        cur = conn.cursor()
        try:
            cur.execute(
                """
                SELECT citizen_id, password_hash, full_name
                FROM citizens
                WHERE username = %s OR email = %s
                """,
                (username_or_email, username_or_email.lower())
            )
            citizen = cur.fetchone()
        finally:
            cur.close()
            conn.close()

        if citizen and check_password_hash(citizen[1], password):
            session.clear()
            session["citizen_id"] = citizen[0]
            session["citizen_name"] = citizen[2]
            return redirect(url_for("citizen_dashboard"))

        return render_template("login.html", error="Invalid username/email or password")

    return render_template("login.html")


# Citizen Dashboard: show only complaints submitted by this citizen
@app.route("/citizen-dashboard")
@citizen_required
def citizen_dashboard():
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT complaint_id, category, description, location, status, created_at
            FROM complaints
            WHERE citizen_id = %s
            ORDER BY complaint_id DESC
            """,
            (session["citizen_id"],)
        )
        complaints = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    return render_template(
        "citizen_dashboard.html",
        citizen_name=session.get("citizen_name", "Citizen"),
        complaints=complaints
    )


# Citizen Logout
@app.route("/citizen-logout")
@citizen_required
def citizen_logout():
    session.clear()
    return redirect(url_for("home"))


# Admin Login
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if session.get("admin_logged_in"):
        return redirect(url_for("admin"))

    if request.method == "POST":

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        correct_username = os.environ.get("ADMIN_USERNAME", "")
        correct_password = os.environ.get("ADMIN_PASSWORD", "")

        if (
            correct_username
            and correct_password
            and hmac.compare_digest(username, correct_username)
            and hmac.compare_digest(password, correct_password)
        ):
            session.clear()
            session["admin_logged_in"] = True
            return redirect(url_for("admin"))

        return render_template(
            "admin_login.html",
            error="Invalid username or password"
        )

    return render_template("admin_login.html")


# Admin Logout
@app.route("/admin-logout")
@admin_required
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))
# Create Officer Account (Admin Only)
@app.route("/create-officer", methods=["GET", "POST"])
@admin_required
def create_officer():

    if request.method == "POST":

        officer_name = request.form.get("officer_name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        department = request.form.get("department", "").strip()

        if not all([officer_name, username, password, department]):
            return render_template(
                "create_officer.html",
                error="All fields are required"
            )

        password_hash = generate_password_hash(password)

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            cur.execute(
                """
                INSERT INTO officers
                (officer_name, username, password_hash, department)
                VALUES (%s, %s, %s, %s)
                """,
                (officer_name, username, password_hash, department)
            )
            conn.commit()

        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return render_template(
                "create_officer.html",
                error="Username already exists"
            )

        finally:
            cur.close()
            conn.close()

        return render_template(
            "create_officer.html",
            success="Officer account created successfully!"
        )

    return render_template("create_officer.html")

# Officer Login
@app.route("/officer-login", methods=["GET", "POST"])
def officer_login():

    if session.get("officer_id"):
        return redirect(url_for("officer_dashboard"))

    if request.method == "POST":

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            cur.execute(
                """
                SELECT officer_id, password_hash
                FROM officers
                WHERE username = %s
                """,
                (username,)
            )

            officer = cur.fetchone()

        finally:
            cur.close()
            conn.close()

        if officer and check_password_hash(officer[1], password):

            session.clear()
            session["officer_id"] = officer[0]

            return redirect(url_for("officer_dashboard"))

        return render_template(
            "officer_login.html",
            error="Invalid username or password"
        )

    return render_template("officer_login.html")


# Officer Dashboard
@app.route("/officer")
@officer_required
def officer_dashboard():

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT complaint_id, category, description,
                   location, status, photo_path, created_at
            FROM complaints
            WHERE assigned_officer_id = %s
            ORDER BY complaint_id DESC
            """,
            (session["officer_id"],)
        )

        complaints = cur.fetchall()

    finally:
        cur.close()
        conn.close()

    return render_template(
        "officer_dashboard.html",
        complaints=complaints
    )


# Officer Update Complaint Status
@app.route(
    "/officer-update-status/<int:complaint_id>",
    methods=["POST"]
)
@officer_required
def officer_update_status(complaint_id):

    status = request.form.get("status")

    allowed_statuses = ["In Progress", "Resolved"]

    if status not in allowed_statuses:
        return "Invalid status", 400

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            UPDATE complaints
            SET status = %s
            WHERE complaint_id = %s
            AND assigned_officer_id = %s
            """,
            (status, complaint_id, session["officer_id"])
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()

    return redirect(url_for("officer_dashboard"))


# Officer Logout
@app.route("/officer-logout")
@officer_required
def officer_logout():
    session.clear()
    return redirect(url_for("officer_login"))


# Home Page
@app.route("/")
def home():
    return render_template("index.html")


# Complaint Form
@app.route("/complaint")
@citizen_required
def complaint():
    return render_template("complaint.html")


# Submit Complaint with AI and Map Coordinates
@app.route("/submit-complaint", methods=["POST"])
@citizen_required
def submit_complaint():

    description = request.form["description"]
    location = request.form["location"]

    latitude = request.form.get("latitude")
    longitude = request.form.get("longitude")

    if not latitude or not longitude:
        return "Please select a location on the map before submitting."

    try:
        latitude = float(latitude)
        longitude = float(longitude)

        if not (-90 <= latitude <= 90):
            return "Invalid latitude value.", 400

        if not (-180 <= longitude <= 180):
            return "Invalid longitude value.", 400

    except ValueError:
        return "Invalid map coordinates.", 400

    # AI Category Prediction
    description_vector = vectorizer.transform([description])
    category = model.predict(description_vector)[0]

    # Photo Upload
    photo = request.files.get("photo")
    filename = None

    if photo and photo.filename:

        if not allowed_file(photo.filename):
            return "Invalid file type. Upload PNG, JPG or JPEG."

        original_filename = secure_filename(photo.filename)
        extension = original_filename.rsplit(".", 1)[1].lower()

        filename = str(uuid.uuid4()) + "." + extension

        photo.save(
            os.path.join(app.config["UPLOAD_FOLDER"], filename)
        )

    # Save Complaint in PostgreSQL
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            INSERT INTO complaints
            (
                category,
                description,
                location,
                photo_path,
                status,
                latitude,
                longitude,
                citizen_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING complaint_id
            """,
            (
                category,
                description,
                location,
                filename,
                "Pending",
                latitude,
                longitude,
                session["citizen_id"]
            )
        )

        complaint_id = cur.fetchone()[0]
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()

    return render_template(
        "success.html",
        complaint_id=complaint_id,
        category=category,
        latitude=latitude,
        longitude=longitude
    )


# View Uploaded Photos
@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )


# Admin Dashboard (Protected)
@app.route("/admin")
@admin_required
def admin():

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute("SELECT COUNT(*) FROM complaints")
        total = cur.fetchone()[0]

        cur.execute(
            "SELECT COUNT(*) FROM complaints WHERE status = 'Pending'"
        )
        pending = cur.fetchone()[0]

        cur.execute(
            "SELECT COUNT(*) FROM complaints WHERE status = 'In Progress'"
        )
        in_progress = cur.fetchone()[0]

        cur.execute(
            "SELECT COUNT(*) FROM complaints WHERE status = 'Resolved'"
        )
        resolved = cur.fetchone()[0]

        # Get complaints and their assigned officer names
        cur.execute("""
            SELECT c.complaint_id, c.category, c.description,
                   c.location, c.status, c.photo_path, c.created_at,
                   c.assigned_officer_id, o.officer_name,
                   c.latitude, c.longitude
            FROM complaints c
            LEFT JOIN officers o
                ON c.assigned_officer_id = o.officer_id
            ORDER BY c.complaint_id DESC
        """)
        complaints = cur.fetchall()

        # Prepare complaint locations for the Admin Dashboard map.
        # Keep only complaints that have valid latitude and longitude.
        map_complaints = []

        for complaint in complaints:
            latitude = complaint[9]
            longitude = complaint[10]

            if latitude is None or longitude is None:
                continue

            try:
                latitude = float(latitude)
                longitude = float(longitude)
            except (TypeError, ValueError):
                continue

            if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                continue

            map_complaints.append({
                "complaint_id": complaint[0],
                "category": complaint[1],
                "location": complaint[3],
                "status": complaint[4],
                "latitude": latitude,
                "longitude": longitude
            })

        # Get officers for the assignment dropdown
        cur.execute("""
            SELECT officer_id, officer_name, department
            FROM officers
            ORDER BY officer_name
        """)
        officers = cur.fetchall()

    finally:
        cur.close()
        conn.close()

    return render_template(
        "admin.html",
        total=total,
        pending=pending,
        in_progress=in_progress,
        resolved=resolved,
        complaints=complaints,
        officers=officers,
        map_complaints=map_complaints
    )


# Assign Complaint to Officer (Admin Only)
@app.route("/assign-officer/<int:complaint_id>", methods=["POST"])
@admin_required
def assign_officer(complaint_id):

    officer_id = request.form.get("officer_id", "")

    if not officer_id.isdigit():
        return "Please select a valid officer", 400

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            "SELECT officer_id FROM officers WHERE officer_id = %s",
            (int(officer_id),)
        )
        officer = cur.fetchone()

        if not officer:
            return "Invalid officer selected", 400

        cur.execute(
            """
            UPDATE complaints
            SET assigned_officer_id = %s
            WHERE complaint_id = %s
            """,
            (int(officer_id), complaint_id)
        )

        if cur.rowcount == 0:
            return "Complaint not found", 404

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()

    return redirect(url_for("admin"))


# Update Complaint Status (Admin Protected)
@app.route("/update-status/<int:complaint_id>", methods=["POST"])
@admin_required
def update_status(complaint_id):

    status = request.form.get("status")

    allowed_statuses = [
        "Pending",
        "In Progress",
        "Resolved"
    ]

    if status not in allowed_statuses:
        return "Invalid status", 400

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            UPDATE complaints
            SET status = %s
            WHERE complaint_id = %s
            """,
            (status, complaint_id)
        )
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()

    return redirect(url_for("admin"))


# Track Complaint Page
@app.route("/track")
def track():
    return render_template("track.html")


# Track Complaint Result
@app.route("/track-complaint", methods=["GET", "POST"])
def track_complaint():

    if request.method == "GET":
        return redirect(url_for("track"))

    complaint_id = request.form.get("complaint_id", "").strip()

    if not complaint_id.isdigit():
        return "Please enter a valid Complaint ID."

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT complaint_id, category, description,
                   location, status, created_at, photo_path
            FROM complaints
            WHERE complaint_id = %s
            """,
            (complaint_id,)
        )

        complaint = cur.fetchone()

    finally:
        cur.close()
        conn.close()

    if complaint:
        return render_template(
            "track_result.html",
            complaint=complaint
        )

    return "Complaint ID not found!"


if __name__ == "__main__":
    app.run(debug=True)