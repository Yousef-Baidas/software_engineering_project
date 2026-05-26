from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify

from db import init_db, seed_users, get_conn

import auth as auth_module

import chatbot

import kb as kb_module

import ollama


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

    # fetch the recent history before saving the new message so the prompt does not repeat the current turn

    c.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT 6",

              (conversation["id"],))

    recent = list(reversed([dict(m) for m in c.fetchall()]))

    c.execute("INSERT INTO messages (conversation_id, sender, content) VALUES (?, 'customer', ?)",

              (conversation["id"], user_message))

    conn.commit()

    if conversation["status"] == "escalated":

        conn.close()

        return jsonify({"reply": None, "offer_escalation": False, "status": "escalated"})

    c.execute("SELECT key, value FROM config")

    config = {row["key"]: row["value"] for row in c.fetchall()}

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


@app.route("/admin")

def admin_home():

    if session.get("role") != "admin":

        return redirect(url_for("login_page"))

    return render_template("admin_home.html")


@app.route("/admin/conversations")

def admin_conversations():

    if session.get("role") != "admin":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("""
        SELECT conversations.*, users.username
        FROM conversations
        JOIN users ON conversations.user_id = users.id
        ORDER BY conversations.id DESC
    """)

    conversations = [dict(r) for r in c.fetchall()]

    conn.close()

    return render_template("admin_conversations.html", conversations=conversations)


@app.route("/admin/conversations/<int:conv_id>", methods=["GET", "POST"])

def admin_conversation_detail(conv_id):

    if session.get("role") != "admin":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT conversations.*, users.username FROM conversations JOIN users ON conversations.user_id = users.id WHERE conversations.id = ?",

              (conv_id,))

    row = c.fetchone()

    c.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC", (conv_id,))

    messages = [dict(m) for m in c.fetchall()]

    c.execute("SELECT value FROM config WHERE key = 'model'")

    model = c.fetchone()["value"]

    conn.close()

    candidate = None

    if request.method == "POST":

        candidate = kb_module.summarize_conversation(messages, model)

    return render_template("admin_conversation_detail.html",

                           conv=dict(row), username=row["username"],

                           messages=messages, candidate=candidate)


@app.route("/admin/generate-candidate/<int:conv_id>", methods=["POST"])

def admin_generate_candidate(conv_id):

    if session.get("role") != "admin":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC", (conv_id,))

    messages = [dict(m) for m in c.fetchall()]

    c.execute("SELECT value FROM config WHERE key = 'model'")

    model = c.fetchone()["value"]

    conn.close()

    kb_module.summarize_conversation(messages, model)

    flash("KB candidate generated.")

    return redirect(url_for("admin_conversation_detail", conv_id=conv_id))


@app.route("/admin/kb")

def admin_kb():

    if session.get("role") != "admin":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT * FROM kb_candidates WHERE status = 'pending' ORDER BY id DESC")

    candidates = [dict(r) for r in c.fetchall()]

    conn.close()

    return render_template("admin_kb.html", candidates=candidates)


@app.route("/admin/kb/save", methods=["POST"])

def admin_kb_save():

    if session.get("role") != "admin":

        return redirect(url_for("login_page"))

    text = request.form.get("text", "").strip()

    source = request.form.get("source")

    candidate_id = request.form.get("candidate_id")

    if text:

        kb_module.add_entry(text)

    if candidate_id:

        conn = get_conn()

        c = conn.cursor()

        c.execute("UPDATE kb_candidates SET status = 'saved' WHERE id = ?", (candidate_id,))

        conn.commit()

        conn.close()

    flash("Entry saved to knowledge base.")

    return redirect(url_for("admin_kb"))


@app.route("/admin/kb/discard", methods=["POST"])

def admin_kb_discard():

    if session.get("role") != "admin":

        return redirect(url_for("login_page"))

    candidate_id = request.form.get("candidate_id")

    if candidate_id:

        conn = get_conn()

        c = conn.cursor()

        c.execute("UPDATE kb_candidates SET status = 'discarded' WHERE id = ?", (candidate_id,))

        conn.commit()

        conn.close()

    return redirect(url_for("admin_kb"))


@app.route("/admin/config", methods=["GET", "POST"])

def admin_config():

    if session.get("role") != "admin":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    if request.method == "POST":

        system_prompt = request.form.get("system_prompt", "").strip()

        model = request.form.get("model", "").strip()

        c.execute("UPDATE config SET value = ? WHERE key = 'system_prompt'", (system_prompt,))

        c.execute("UPDATE config SET value = ? WHERE key = 'model'", (model,))

        conn.commit()

        flash("Config saved.")

    c.execute("SELECT key, value FROM config")

    config = {row["key"]: row["value"] for row in c.fetchall()}

    conn.close()

    try:

        models = [m["model"] for m in ollama.list()["models"]]

    except Exception:

        models = ["qwen3.5:4b", "phi4-mini:3.8b"]

    return render_template("admin_config.html",

                           system_prompt=config.get("system_prompt", ""),

                           current_model=config.get("model", "qwen3.5:4b"),

                           models=models)


@app.route("/agent/inbox")

def agent_inbox():

    if session.get("role") != "agent":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("""
        SELECT escalations.*, users.username, conversations.status as conv_status
        FROM escalations
        JOIN conversations ON escalations.conversation_id = conversations.id
        JOIN users ON conversations.user_id = users.id
        ORDER BY escalations.created_at ASC
    """)

    escalations = [dict(r) for r in c.fetchall()]

    conn.close()

    return render_template("agent_inbox.html", escalations=escalations)


@app.route("/agent/inbox/<int:escalation_id>/claim", methods=["POST"])

def agent_claim(escalation_id):

    if session.get("role") != "agent":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("UPDATE escalations SET status = 'in_progress', assigned_agent_id = ? WHERE id = ?",

              (session["user_id"], escalation_id))

    c.execute("SELECT conversation_id FROM escalations WHERE id = ?", (escalation_id,))

    row = c.fetchone()

    conn.commit()

    conn.close()

    return redirect(url_for("agent_chat", conv_id=row["conversation_id"]))


@app.route("/agent/chat/<int:conv_id>")

def agent_chat(conv_id):

    if session.get("role") != "agent":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("SELECT conversations.*, users.username FROM conversations JOIN users ON conversations.user_id = users.id WHERE conversations.id = ?",

              (conv_id,))

    conv = c.fetchone()

    c.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC", (conv_id,))

    messages = [dict(m) for m in c.fetchall()]

    c.execute("SELECT status FROM escalations WHERE conversation_id = ? ORDER BY id DESC LIMIT 1",

              (conv_id,))

    esc = c.fetchone()

    conn.close()

    return render_template("agent_chat.html",

                           conv_id=conv_id,

                           username=conv["username"],

                           messages=messages,

                           escalation_status=esc["status"] if esc else "closed")


@app.route("/agent/chat/<int:conv_id>/reply", methods=["POST"])

def agent_reply(conv_id):

    if session.get("role") != "agent":

        return redirect(url_for("login_page"))

    content = request.form.get("content", "").strip()

    if content:

        conn = get_conn()

        c = conn.cursor()

        c.execute("INSERT INTO messages (conversation_id, sender, content) VALUES (?, 'agent', ?)",

                  (conv_id, content))

        conn.commit()

        conn.close()

    return redirect(url_for("agent_chat", conv_id=conv_id))


@app.route("/agent/chat/<int:conv_id>/close", methods=["POST"])

def agent_close(conv_id):

    if session.get("role") != "agent":

        return redirect(url_for("login_page"))

    conn = get_conn()

    c = conn.cursor()

    c.execute("UPDATE escalations SET status = 'closed' WHERE conversation_id = ?", (conv_id,))

    c.execute("UPDATE conversations SET status = 'resolved' WHERE id = ?", (conv_id,))

    c.execute("INSERT INTO messages (conversation_id, sender, content) VALUES (?, 'agent', 'Conversation closed.')",

              (conv_id,))

    conn.commit()

    conn.close()

    return redirect(url_for("agent_inbox"))


if __name__ == "__main__":

    init_db()

    seed_users()

    app.run(debug=True)
