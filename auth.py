"""Signup, login, and the login_required route decorator."""

from functools import wraps

from flask import session, redirect, url_for

from werkzeug.security import generate_password_hash, check_password_hash

from db import get_conn


def signup(username, password, role="customer"):

    conn = get_conn()

    c = conn.cursor()

    c.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",

              (username, generate_password_hash(password), role))

    conn.commit()

    conn.close()


def login(username, password):

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE username = ?", (username,))

    user = c.fetchone()

    conn.close()

    if user and check_password_hash(user["password_hash"], password):

        return dict(user)

    return None


def current_user():

    user_id = session.get("user_id")

    if not user_id:

        return None

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE id = ?", (user_id,))

    user = c.fetchone()

    conn.close()

    return dict(user) if user else None


def login_required(role=None):

    """Decorator factory: redirect to login if signed out, or home if the role does not match."""

    def decorator(f):

        @wraps(f)

        def wrapper(*args, **kwargs):

            user = current_user()

            if not user:

                return redirect(url_for("login_page"))

            if role and user["role"] != role:

                return redirect(url_for("index"))

            return f(*args, **kwargs)

        return wrapper

    return decorator
