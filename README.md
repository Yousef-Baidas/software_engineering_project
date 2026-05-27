# AI Customer Service Chatbot

A simple customer service chatbot built with Flask, Qdrant, and Ollama.

## Requirements

- Python 3.10+
- Docker
- Ollama

## Setup

Create and activate a virtual environment:

```
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

Install dependencies:

```
pip install -r requirements.txt
```

Pull the language models:

```
ollama pull llama3.2:3b
```

## Running

Start three services in separate terminals:

```
ollama serve
```

```
# Windows
docker run -p 6333:6333 -v "%cd%/qdrant_storage:/qdrant/storage" qdrant/qdrant

# Linux / macOS
docker run -p 6333:6333 -v "$(pwd)/qdrant_storage:/qdrant/storage" qdrant/qdrant
```

```
python app.py
```

Open http://localhost:5000

The first run creates the database and seeds two accounts:

- admin / admin
- agent / agent

Customer accounts are created via the sign up page.

## Sample data

To give the chatbot something to answer from, load the sample knowledge base
(with Qdrant running):

```
python seed_kb.py
```

This fills the knowledge base with the policies of a fake online store so the bot
can answer questions about returns, shipping, payment, and so on.

## Tests

### Automated unit tests

Activate the virtual environment first. The knowledge base test also needs Qdrant
running (see Running above); the others run on their own.

Run everything:

```
python -m unittest discover tests
```

Run one test class at a time:

```
python -m unittest tests.test_units.TestAuthLogin        # login: correct, wrong password, unknown user
python -m unittest tests.test_units.TestBuildPrompt      # prompt has the escalation rule, KB context, right roles
python -m unittest tests.test_units.TestEscalationToken  # stripping the [OFFER_ESCALATION] token
python -m unittest tests.test_units.TestKnowledgeBase    # embed + Qdrant search (needs Qdrant)
```

Run a single test:

```
python -m unittest tests.test_units.TestAuthLogin.test_login_wrong_password
```

### Manual testing

The chatbot replies, escalation UI, and admin pipeline need a running app plus
Ollama and Qdrant, so check these by hand. Use a normal window for the customer
and an incognito window for the agent/admin so both stay logged in at once.

- Auth: sign up a customer, log in, confirm a wrong password is rejected.
- Access control: while logged in as a customer, visit /admin and /agent/inbox
  and confirm you are redirected away.
- Chat: send a message and get a reply. Add a knowledge base entry as admin, then
  ask about it as a customer to confirm the answer uses it.
- Escalation: click "Talk to a human", then as the agent claim the chat, reply,
  and close it. Confirm the customer sees the reply and the closing message in
  their chat history.
- Admin: open a conversation, generate a knowledge base candidate from it, approve
  it under Knowledge Base, and change the model or system prompt under Config.
