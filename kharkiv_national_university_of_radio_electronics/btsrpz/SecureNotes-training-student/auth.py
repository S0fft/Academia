from __future__ import annotations

import secrets
import time

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.security import check_password_hash

from database import get_db, hash_password
from security import (
    audit_event,
    audit_standalone,
    start_session,
    end_session,
    valid_username,
    valid_registration_password,
    valid_login_password,
)

bp = Blueprint("auth", __name__)

MAX_FAILED_ATTEMPTS = 5
LOGIN_WINDOW = 60
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


@bp.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if not valid_username(username) or not valid_registration_password(password):
            audit_standalone(
                "WARNING", "register", "validation_denied", claimed_username=username
            )
            flash("Некоректне ім’я користувача або пароль.")
            return render_template("register.html")

        db = get_db()

        with db:
            db.execute("BEGIN IMMEDIATE")

            if db.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone():
                flash("Такий користувач уже існує.")
            else:
                result = db.execute(
                    "INSERT INTO users (username, password) VALUES (?, ?)",
                    (username, hash_password(password)),
                )

                audit_event(
                    db, "INFO", "register", "success", subject_id=result.lastrowid
                )

                flash("Користувача створено. Тепер увійдіть.")
                return redirect(url_for("auth.login"))

    return render_template("register.html")


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if not valid_username(username):
            audit_standalone("WARNING", "login", "failure", claimed_username=username)
            flash("Невірне ім’я користувача або пароль.")
            return render_template("login.html")

        db = get_db()

        with db:
            db.execute("BEGIN IMMEDIATE")
            now = time.time()

            db.execute(
                "DELETE FROM login_attempts WHERE window_start <= ?",
                (now - LOGIN_WINDOW,),
            )

            attempt = db.execute(
                "SELECT failures FROM login_attempts WHERE username = ?",
                (username,),
            ).fetchone()

            if attempt is not None and attempt["failures"] >= MAX_FAILED_ATTEMPTS:
                audit_event(
                    db, "WARNING", "login", "rate_limited", claimed_username=username
                )

                flash("Забагато спроб входу. Спробуйте пізніше.")
                return render_template("login.html"), 429

            user = db.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,),
            ).fetchone()

            stored_hash = user["password"] if user is not None else DUMMY_PASSWORD_HASH

            authenticated = (
                valid_login_password(password)
                and check_password_hash(stored_hash, password)
                and user is not None
            )

            if not authenticated:
                db.execute(
                    """
                    INSERT INTO login_attempts (username, failures, window_start)
                    VALUES (?, 1, ?)
                    ON CONFLICT(username)
                    DO UPDATE SET failures = failures + 1
                    """,
                    (username, now),
                )

                audit_event(
                    db, "WARNING", "login", "failure", claimed_username=username
                )

        if authenticated:
            start_session(user["id"])
            return redirect(url_for("notes.index"))

        flash("Невірне ім’я користувача або пароль.")

    return render_template("login.html")


@bp.route("/logout", methods=("POST",))
def logout():
    end_session()
    return redirect(url_for("auth.login"))
