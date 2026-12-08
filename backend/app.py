
import os
import sqlite3
from functools import wraps

from flask import (
    Flask,
    request,
    jsonify,
    session,
    redirect,
    send_from_directory
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# -------------------------------
# Folder and Database Setup
# -------------------------------

FRONTEND_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend")
)

DATABASE_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "database")
)

os.makedirs(DATABASE_FOLDER, exist_ok=True)

DATABASE_PATH = os.path.join(DATABASE_FOLDER, "users.db")


# -------------------------------
# Flask Application
# -------------------------------

app = Flask(
    __name__,
    static_folder=FRONTEND_FOLDER,
    static_url_path=""
)

# Development secret
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "change-this-development-secret"
)


# -------------------------------
# Database Connection
# -------------------------------

def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# -------------------------------
# Create Database Tables
# -------------------------------

def create_table():

    connection = get_db_connection()

    # Users Table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    # Complaints Table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            incident_date TEXT NOT NULL,
            status TEXT DEFAULT 'Submitted',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    connection.commit()
    connection.close()


create_table()


# -------------------------------
# Login Required Decorator
# -------------------------------

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect("/login")

        return function(*args, **kwargs)

    return wrapper


# -------------------------------
# Frontend Page Routes
# -------------------------------

# Home Page
@app.route("/")
def home():
    return send_from_directory(
        FRONTEND_FOLDER,
        "index.html"
    )


# Login Page
@app.route("/login")
def login_page():
    return send_from_directory(
        FRONTEND_FOLDER,
        "login.html"
    )


# Register Page
@app.route("/register")
def register_page():
    return send_from_directory(
        FRONTEND_FOLDER,
        "register.html"
    )


# Dashboard Page
@app.route("/dashboard")
@login_required
def dashboard_page():
    return send_from_directory(
        FRONTEND_FOLDER,
        "dashboard.html"
    )


# Complaint Page
@app.route("/complaint")
@login_required
def complaint_page():
    return send_from_directory(
        FRONTEND_FOLDER,
        "complaint.html"
    )


# -------------------------------
# User Registration API
# -------------------------------

@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({
            "message": "Please fill all fields."
        }), 400

    if len(password) < 8:
        return jsonify({
            "message": "Password must contain at least 8 characters."
        }), 400

    hashed_password = generate_password_hash(password)

    connection = get_db_connection()

    try:

        connection.execute("""
            INSERT INTO users (name, email, password)
            VALUES (?, ?, ?)
        """, (name, email, hashed_password))

        connection.commit()

        return jsonify({
            "message": "Registration successful. Please login."
        }), 201

    except sqlite3.IntegrityError:

        return jsonify({
            "message": "This email is already registered."
        }), 409

    finally:
        connection.close()


# -------------------------------
# User Login API
# -------------------------------

@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    connection = get_db_connection()

    user = connection.execute("""
        SELECT * FROM users
        WHERE email = ?
    """, (email,)).fetchone()

    connection.close()

    if user is None or not check_password_hash(
        user["password"], password
    ):

        return jsonify({
            "message": "Invalid email or password."
        }), 401

    session["user_id"] = user["id"]
    session["user_name"] = user["name"]

    return jsonify({
        "message": "Login successful.",
        "redirect": "/dashboard"
    })


# -------------------------------
# Get Current User Details
# -------------------------------

@app.route("/api/me")
@login_required
def current_user():

    return jsonify({
        "name": session["user_name"]
    })


# -------------------------------
# User Logout API
# -------------------------------

@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "message": "Logged out successfully.",
        "redirect": "/login"
    })


# -------------------------------
# Submit Cybercrime Complaint
# -------------------------------

@app.route("/api/complaints", methods=["POST"])
@login_required
def submit_complaint():

    data = request.get_json(silent=True) or {}

    category = data.get("category", "").strip()
    description = data.get("description", "").strip()
    incident_date = data.get("incident_date", "").strip()

    if not category or not description or not incident_date:

        return jsonify({
            "message": "Please fill all complaint fields."
        }), 400

    if len(description) < 20:

        return jsonify({
            "message": "Description must contain at least 20 characters."
        }), 400

    connection = get_db_connection()

    connection.execute("""
        INSERT INTO complaints (
            user_id,
            category,
            description,
            incident_date
        )
        VALUES (?, ?, ?, ?)
    """, (
        session["user_id"],
        category,
        description,
        incident_date
    ))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Complaint submitted successfully!"
    }), 201


# -------------------------------
# View My Complaints
# -------------------------------

@app.route("/api/my-complaints")
@login_required
def my_complaints():

    connection = get_db_connection()

    complaints = connection.execute("""
        SELECT
            id,
            category,
            description,
            incident_date,
            status,
            created_at
        FROM complaints
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    connection.close()

    return jsonify([
        dict(complaint) for complaint in complaints
    ])


# -------------------------------
# Run Flask Application
# -------------------------------

if __name__ == "__main__":
    app.run(debug=True)
