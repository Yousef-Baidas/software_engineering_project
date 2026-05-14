from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify

from db import init_db, seed_users, get_conn

import auth as auth_module

import chatbot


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


@app.route("/chat")
def chat_page():

    if not session.get("user_id") or session.get("role") != "customer":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM conversations WHERE user_id = ? AND status != 'resolved' ORDER BY id DESC LIMIT 1",
              (session["user_id"],))

    conversation = c.fetchone()

    if not conversation:

        c.execute("INSERT INTO conversations (user_id, status) VALUES (?, 'active')",
                  (session["user_id"],))

        conn.commit()

        c.execute("SELECT * FROM conversations WHERE id = ?", (c.lastrowid,))

        conversation = c.fetchone()

    conversation = dict(conversation)

    c.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC",
              (conversation["id"],))

    messages = [dict(m) for m in c.fetchall()]

    conn.close()

    return render_template("chat.html", conversation=conversation, messages=messages)


@app.route("/chat/message", methods=["POST"])
def chat_message():

    if not session.get("user_id") or session.get("role") != "customer":

        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json()

    user_message = data.get("message", "").strip()

    if not user_message:

        return jsonify({"error": "empty message"}), 400

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM conversations WHERE user_id = ? AND status != 'resolved' ORDER BY id DESC LIMIT 1",
              (session["user_id"],))

    conversation = dict(c.fetchone())

    c.execute("INSERT INTO messages (conversation_id, sender, content) VALUES (?, 'customer', ?)",
              (conversation["id"], user_message))

    conn.commit()

    if conversation["status"] == "escalated":

        conn.close()

        return jsonify({"reply": None, "offer_escalation": False, "status": "escalated"})

    c.execute("SELECT key, value FROM config")

    config = {row["key"]: row["value"] for row in c.fetchall()}

    c.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT 6",
              (conversation["id"],))

    recent = list(reversed([dict(m) for m in c.fetchall()]))

    conn.close()

    reply_text, offer = chatbot.reply(
        conversation["id"],
        user_message,
        config.get("system_prompt", ""),
        config.get("model", "qwen3.5:4b"),
        recent
    )

    conn = get_conn()

    c = conn.cursor()

    c.execute("INSERT INTO messages (conversation_id, sender, content) VALUES (?, 'bot', ?)",
              (conversation["id"], reply_text))

    conn.commit()

    conn.close()

    return jsonify({"reply": reply_text, "offer_escalation": offer, "status": "active"})


@app.route("/chat/poll")
def chat_poll():

    if not session.get("user_id"):

        return jsonify([])

    since = int(request.args.get("since", 0))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM conversations WHERE user_id = ? AND status != 'resolved' ORDER BY id DESC LIMIT 1",
              (session["user_id"],))

    conversation = c.fetchone()

    if not conversation:

        conn.close()

        return jsonify([])

    c.execute("SELECT * FROM messages WHERE conversation_id = ? AND id > ? ORDER BY id ASC",
              (conversation["id"], since))

    messages = [dict(m) for m in c.fetchall()]

    conn.close()

    return jsonify(messages)


@app.route("/chat/escalate", methods=["POST"])
def escalate():

    if not session.get("user_id") or session.get("role") != "customer":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM conversations WHERE user_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1",
              (session["user_id"],))

    conversation = c.fetchone()

    if conversation:

        c.execute("UPDATE conversations SET status = 'escalated' WHERE id = ?",
                  (conversation["id"],))

        c.execute("INSERT INTO escalations (conversation_id, status) VALUES (?, 'pending')",
                  (conversation["id"],))

        c.execute("INSERT INTO messages (conversation_id, sender, content) VALUES (?, 'bot', 'I am connecting you to a human agent. Please wait.')",
                  (conversation["id"],))

        conn.commit()

    conn.close()

    return redirect(url_for("chat_page"))


@app.route("/history")
def history_page():

    if not session.get("user_id") or session.get("role") != "customer":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM conversations WHERE user_id = ? ORDER BY id DESC",
              (session["user_id"],))

    conversations = [dict(r) for r in c.fetchall()]

    conn.close()

    return render_template("history.html", conversations=conversations)


@app.route("/history/<int:conv_id>")
def history_detail(conv_id):

    if not session.get("user_id") or session.get("role") != "customer":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM conversations WHERE id = ? AND user_id = ?",
              (conv_id, session["user_id"]))

    conv = c.fetchone()

    if not conv:

        conn.close()

        return redirect(url_for("history_page"))

    c.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC", (conv_id,))

    messages = [dict(m) for m in c.fetchall()]

    conn.close()

    return render_template("history_detail.html", conv=dict(conv), messages=messages)


if __name__ == "__main__":

    init_db()

    seed_users()

    app.run(debug=True)
