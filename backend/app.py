
import os
import sqlite3
from functools import wraps

from flask import (
    Flask, request, jsonify, session,
    redirect, send_from_directory
)
from werkzeug.security import generate_password_hash, check_password_hash

# Frontend files are served from the existing frontend folder
FRONTEND_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend")
)

DATABASE_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "database")
)

os.makedirs(DATABASE_FOLDER, exist_ok=True)

DATABASE_PATH = os.path.join(DATABASE_FOLDER, "users.db")

app = Flask(
    __name__,
    static_folder=FRONTEND_FOLDER,
    static_url_path=""
)

# Development secret. Replace with a private environment secret before deployment.
app.secret_key = os.environ.get(
    "SECRET_KEY", "change-this-development-secret"
)


def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def create_table():
    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


create_table()


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")

        return function(*args, **kwargs)

    return wrapper


# Home page
@app.route("/")
def home():
    return send_from_directory(FRONTEND_FOLDER, "index.html")


# Login page
@app.route("/login")
def login_page():
    return send_from_directory(FRONTEND_FOLDER, "login.html")


# Registration page
@app.route("/register")
def register_page():
    return send_from_directory(FRONTEND_FOLDER, "register.html")


# Dashboard page
@app.route("/dashboard")
@login_required
def dashboard_page():
    return send_from_directory(FRONTEND_FOLDER, "dashboard.html")


# Register API
@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"message": "Please fill all fields."}), 400

    if len(password) < 8:
        return jsonify({
            "message": "Password must contain at least 8 characters."
        }), 400

    hashed_password = generate_password_hash(password)

    connection = get_db_connection()

    try:
        connection.execute(
            "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
            (name, email, hashed_password)
        )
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


# Login API
@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    connection = get_db_connection()

    user = connection.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    ).fetchone()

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


# Get current user details
@app.route("/api/me")
@login_required
def current_user():
    return jsonify({
        "name": session["user_name"]
    })


# Logout API
@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()

    return jsonify({
        "message": "Logged out successfully.",
        "redirect": "/login"
    })


if __name__ == "__main__":
    app.run(debug=True)
