import os
import sqlite3
from pathlib import Path
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-this-later")

DB_PATH = Path(__file__).resolve().parent / "tasks.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT NOT NULL,
                due TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        columns = [row["name"] for row in conn.execute("PRAGMA table_info(tasks)").fetchall()]
        if "user_id" not in columns:
            conn.execute("ALTER TABLE tasks ADD COLUMN user_id INTEGER")


init_db()


def current_user_id():
    return session.get("user_id")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Please enter both a username and password.")
            return redirect(url_for("register"))

        password_hash = generate_password_hash(password)
        try:
            with get_db() as conn:
                conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, password_hash),
                )
            flash("Account created! Please log in.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That username is already taken.")
            return redirect(url_for("register"))

    return render_template("register.html", page_title="Register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))

        flash("Invalid username or password.")
        return redirect(url_for("login"))

    return render_template("login.html", page_title="Login")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
def home():
    uid = current_user_id()
    if not uid:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        due = request.form.get("due", "").strip() or "No due date"
        status = request.form.get("status", "Pending")

        if title:
            with get_db() as conn:
                conn.execute(
                    "INSERT INTO tasks (user_id, title, due, status) VALUES (?, ?, ?, ?)",
                    (uid, title, due, status),
                )

        return redirect(url_for("home"))

    with get_db() as conn:
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC", (uid,)
        ).fetchall()

    return render_template(
        "index.html",
        page_title="Flask Task Board",
        tasks=tasks,
        username=session.get("username"),
    )


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle_task(task_id):
    uid = current_user_id()
    if not uid:
        return redirect(url_for("login"))

    with get_db() as conn:
        task = conn.execute(
            "SELECT status FROM tasks WHERE id = ? AND user_id = ?", (task_id, uid)
        ).fetchone()
        if task:
            new_status = "Pending" if task["status"] == "Done" else "Done"
            conn.execute(
                "UPDATE tasks SET status = ? WHERE id = ? AND user_id = ?",
                (new_status, task_id, uid),
            )
    return redirect(url_for("home"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    uid = current_user_id()
    if not uid:
        return redirect(url_for("login"))

    with get_db() as conn:
        conn.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, uid)
        )
    return redirect(url_for("home"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "0") == "1")