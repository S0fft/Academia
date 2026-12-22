from __future__ import annotations

from functools import wraps

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from database import get_db
from security import (
    audit_event,
    audit_standalone,
    require_note_access,
    valid_username,
    valid_note_data,
    valid_note_id,
)

bp = Blueprint("notes", __name__)


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user_id is None:
            audit_standalone(
                "WARNING", request.endpoint or "unknown", "authentication_required"
            )
            return redirect(url_for("auth.login"))
        return view(**kwargs)

    return wrapped_view


def get_note(note_id: str):
    if not valid_note_id(note_id):
        return None

    return (
        get_db().execute("SELECT * FROM notes WHERE id = ?", (int(note_id),)).fetchone()
    )


@bp.route("/")
@login_required
def index():
    notes = (
        get_db()
        .execute(
            """
        SELECT notes.*, users.username AS owner_name
        FROM notes JOIN users ON users.id = notes.owner_id
        WHERE notes.owner_id = ?
           OR EXISTS (
               SELECT 1 FROM note_access
               WHERE note_access.note_id = notes.id
                 AND note_access.user_id = ?
           )
        ORDER BY notes.id
        """,
            (g.user_id, g.user_id),
        )
        .fetchall()
    )

    return render_template("index.html", notes=notes)


@bp.route("/notes/new", methods=("GET", "POST"))
@login_required
def create_note():
    if request.method == "POST":
        title = request.form.get("title", "")
        content = request.form.get("content", "")

        if not valid_note_data(title, content):
            audit_standalone(
                "WARNING", "create_note", "validation_denied", subject_id=g.user_id
            )
            flash("Некоректна назва або текст нотатки.")
        else:
            db = get_db()

            with db:
                result = db.execute(
                    "INSERT INTO notes (owner_id, title, content) VALUES (?, ?, ?)",
                    (g.user_id, title, content),
                )

                audit_event(
                    db,
                    "INFO",
                    "create_note",
                    "success",
                    subject_id=g.user_id,
                    object_id=result.lastrowid,
                )

            return redirect(url_for("notes.index"))

    return render_template("note_form.html", note=None)


@bp.route("/notes/<note_id>")
@login_required
def view_note(note_id: str):
    note = require_note_access(get_note(note_id))

    return render_template(
        "note_view.html", note=note, is_owner=note["owner_id"] == g.user_id
    )


@bp.route("/notes/<note_id>/edit", methods=("GET", "POST"))
@login_required
def edit_note(note_id: str):
    if request.method == "POST":
        db = get_db()

        with db:
            db.execute("BEGIN IMMEDIATE")

            note = require_note_access(get_note(note_id), owner_only=True)

            title = request.form.get("title", "")
            content = request.form.get("content", "")

            if not valid_note_data(title, content):
                audit_event(
                    db,
                    "WARNING",
                    "edit_note",
                    "validation_denied",
                    subject_id=g.user_id,
                    object_id=note["id"],
                )
                flash("Некоректна назва або текст нотатки.")
            else:
                db.execute(
                    "UPDATE notes SET title = ?, content = ? WHERE id = ?",
                    (title, content, note["id"]),
                )

                audit_event(
                    db,
                    "INFO",
                    "edit_note",
                    "success",
                    subject_id=g.user_id,
                    object_id=note["id"],
                )

                return redirect(url_for("notes.view_note", note_id=note["id"]))
    else:
        note = require_note_access(get_note(note_id), owner_only=True)

    return render_template("note_form.html", note=note)


@bp.route("/notes/<note_id>/share", methods=("POST",))
@login_required
def share_note(note_id: str):
    db = get_db()

    with db:
        db.execute("BEGIN IMMEDIATE")

        note = require_note_access(get_note(note_id), owner_only=True)

        username = request.form.get("username", "")

        if not valid_username(username):
            audit_event(
                db,
                "WARNING",
                request.endpoint,
                "validation_denied",
                subject_id=g.user_id,
                object_id=note["id"],
            )

            flash("Некоректне ім’я користувача.")

            return redirect(url_for("notes.view_note", note_id=note["id"]))

        recipient = db.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if recipient is None:
            flash("Користувача не знайдено.")
        else:
            result = db.execute(
                "INSERT OR IGNORE INTO note_access (note_id, user_id) VALUES (?, ?)",
                (note["id"], recipient["id"]),
            )

            audit_event(
                db,
                "INFO",
                "share_note",
                "success" if result.rowcount else "unchanged",
                subject_id=g.user_id,
                object_id=note["id"],
            )

            flash("Доступ надано.")

    return redirect(url_for("notes.view_note", note_id=note["id"]))


@bp.route("/notes/<note_id>/revoke", methods=("POST",))
@login_required
def revoke_access(note_id: str):
    db = get_db()

    with db:
        db.execute("BEGIN IMMEDIATE")

        note = require_note_access(get_note(note_id), owner_only=True)

        username = request.form.get("username", "")

        if not valid_username(username):
            audit_event(
                db,
                "WARNING",
                request.endpoint,
                "validation_denied",
                subject_id=g.user_id,
                object_id=note["id"],
            )

            flash("Некоректне ім’я користувача.")

            return redirect(url_for("notes.view_note", note_id=note["id"]))

        recipient = db.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if recipient is not None:
            result = db.execute(
                "DELETE FROM note_access WHERE note_id = ? AND user_id = ?",
                (note["id"], recipient["id"]),
            )

            audit_event(
                db,
                "INFO",
                "revoke_access",
                "success" if result.rowcount else "unchanged",
                subject_id=g.user_id,
                object_id=note["id"],
            )

            flash("Доступ відкликано.")

    return redirect(url_for("notes.view_note", note_id=note["id"]))


@bp.route("/notes/<note_id>/delete", methods=("POST",))
@login_required
def delete_note(note_id: str):
    db = get_db()

    with db:
        db.execute("BEGIN IMMEDIATE")

        note = require_note_access(get_note(note_id), owner_only=True)

        db.execute(
            "DELETE FROM note_access WHERE note_id = ?",
            (note["id"],),
        )

        db.execute(
            "DELETE FROM notes WHERE id = ?",
            (note["id"],),
        )

        audit_event(
            db,
            "INFO",
            "delete_note",
            "success",
            subject_id=g.user_id,
            object_id=note["id"],
        )

    flash("Нотатку видалено.")
    return redirect(url_for("notes.index"))
