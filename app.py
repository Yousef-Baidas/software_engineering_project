from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify

from db import init_db, seed_users, get_conn

import auth as auth_module


app = Flask(__name__)

app.secret_key = "change-this-in-production"


@app.route("/")
def index():

    return render_template("index.html")


@app.route("/signup", methods=["GET", "POST"])
def signup_page():

    if request.method == "POST":

        username = request.form["username"].strip()

        password = request.form["password"]

        try:

            auth_module.signup(username, password, role="customer")

            flash("Account created. Please log in.")

            return redirect(url_for("login_page"))

        except Exception:

            flash("Username already taken.")

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login_page():

    if request.method == "POST":

        username = request.form["username"].strip()

        password = request.form["password"]

        user = auth_module.login(username, password)

        if user:

            session["user_id"] = user["id"]

            session["username"] = user["username"]

            session["role"] = user["role"]

            if user["role"] == "admin":

                return redirect(url_for("admin_home"))

            elif user["role"] == "agent":

                return redirect(url_for("agent_inbox"))

            else:

                return redirect(url_for("chat_page"))

        flash("Invalid username or password.")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("index"))


if __name__ == "__main__":

    init_db()

    seed_users()

    app.run(debug=True)
