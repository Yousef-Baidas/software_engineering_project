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
ollama pull qwen3.5:4b
ollama pull phi4-mini:3.8b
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

## Tests

```
python -m unittest discover tests
```

Note: the KB test requires Qdrant to be running.
