from __future__ import annotations

import os
from datetime import datetime, timezone

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.pool import NullPool
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "local-development-secret-change-me")

# LOCAL: no cloud variable -> SQLite.
# VERCEL: Neon provides DATABASE_URL and DATABASE_URL_UNPOOLED.
# Prefer the unpooled URL because each Vercel invocation is short-lived.
database_url = (
    os.getenv("DATABASE_URL_UNPOOLED")
    or os.getenv("DATABASE_URL")
)

if database_url and database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://",
        "postgresql+psycopg://",
        1,
    )
elif database_url and database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1,
    )

using_postgres = bool(database_url)

if not database_url:
    database_url = "sqlite:///kiddo_learning.db"

engine_options = {"pool_pre_ping": True}

# Serverless functions should not keep long-lived local connection pools.
if using_postgres and os.getenv("VERCEL") == "1":
    engine_options["poolclass"] = NullPool

app.config.update(
    SQLALCHEMY_DATABASE_URI=database_url,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SQLALCHEMY_ENGINE_OPTIONS=engine_options,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("VERCEL") == "1",
)

db = SQLAlchemy(app)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    parent_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False, unique=True, index=True)
    child_name = db.Column(db.String(100), nullable=False)
    passcode_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class Progress(db.Model):
    __tablename__ = "progress"
    __table_args__ = (UniqueConstraint("user_id", "activity", name="uq_user_activity"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    activity = db.Column(db.String(30), nullable=False)
    score = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


def initialize_database() -> None:
    """Create missing tables without doing network work during module import."""
    db.create_all()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    try:
        initialize_database()
        db.session.execute(select(1))
        return jsonify({
            "ok": True,
            "database": "connected",
            "driver": "postgresql" if using_postgres else "sqlite",
        })
    except Exception as error:
        db.session.rollback()
        app.logger.exception("Health check failed: %s", error)
        return jsonify({
            "ok": False,
            "database": "disconnected",
            "error": str(error),
        }), 500


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        parent_name = request.form.get("parent_name", "").strip()
        phone = request.form.get("phone", "").strip()
        child_name = request.form.get("child_name", "").strip()
        passcode = request.form.get("passcode", "").strip()

        if not all((parent_name, phone, child_name, passcode)):
            flash("Please fill all fields.")
            return redirect(url_for("register"))

        if not phone.isdigit() or len(phone) < 10 or len(phone) > 15:
            flash("Enter a valid parent mobile number.")
            return redirect(url_for("register"))

        if len(passcode) < 4:
            flash("Passcode must contain at least 4 characters.")
            return redirect(url_for("register"))

        user = User(
            parent_name=parent_name,
            phone=phone,
            child_name=child_name,
            passcode_hash=generate_password_hash(passcode),
        )

        try:
            initialize_database()
            db.session.add(user)
            db.session.commit()
            flash("Account created. You can now log in.")
            return redirect(url_for("login"))
        except IntegrityError:
            db.session.rollback()
            flash("This mobile number is already registered.")
        except SQLAlchemyError as error:
            db.session.rollback()
            app.logger.exception("Registration database error: %s", error)
            flash("Database error. Please try again.")

        return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        passcode = request.form.get("passcode", "").strip()

        try:
            initialize_database()
            user = db.session.scalar(select(User).where(User.phone == phone))
            if user and check_password_hash(user.passcode_hash, passcode):
                session.clear()
                session["user_id"] = user.id
                session["child_name"] = user.child_name
                return redirect(url_for("dashboard"))
            flash("Incorrect phone number or passcode.")
        except SQLAlchemyError as error:
            app.logger.exception("Login database error: %s", error)
            flash("Database connection failed.")

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    progress = {name: 0 for name in ("alphabet", "numbers", "colors", "shapes", "candies")}

    try:
        initialize_database()
        rows = db.session.scalars(
            select(Progress).where(Progress.user_id == session["user_id"])
        ).all()
        for row in rows:
            progress[row.activity] = row.score
    except SQLAlchemyError as error:
        app.logger.exception("Dashboard database error: %s", error)

    return render_template(
        "dashboard.html",
        child_name=session.get("child_name", "Little Learner"),
        progress=progress,
    )


@app.route("/activity/<activity_name>")
def activity(activity_name: str):
    if "user_id" not in session:
        return redirect(url_for("login"))

    allowed = {"alphabet", "numbers", "colors", "shapes", "candies"}
    if activity_name not in allowed:
        return redirect(url_for("dashboard"))

    return render_template("activity.html", activity=activity_name)


@app.route("/save-progress", methods=["POST"])
def save_progress():
    if "user_id" not in session:
        return jsonify({"ok": False, "message": "Not logged in"}), 401

    data = request.get_json(silent=True) or {}
    activity_name = data.get("activity")

    try:
        score = int(data.get("score", 0))
    except (TypeError, ValueError):
        score = 0

    allowed = {"alphabet", "numbers", "colors", "shapes", "candies"}
    if activity_name not in allowed:
        return jsonify({"ok": False, "message": "Invalid activity"}), 400

    score = max(0, min(score, 100))

    try:
        initialize_database()
        row = db.session.scalar(
            select(Progress).where(
                Progress.user_id == session["user_id"],
                Progress.activity == activity_name,
            )
        )
        if row:
            row.score = max(row.score, score)
            row.updated_at = datetime.now(timezone.utc)
        else:
            db.session.add(
                Progress(
                    user_id=session["user_id"],
                    activity=activity_name,
                    score=score,
                )
            )
        db.session.commit()
        return jsonify({"ok": True, "score": score})
    except SQLAlchemyError as error:
        db.session.rollback()
        app.logger.exception("Progress database error: %s", error)
        return jsonify({"ok": False, "message": "Database error"}), 500


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
