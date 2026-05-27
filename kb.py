"""Knowledge base: text embedding, Qdrant search, and conversation summaries."""

from datetime import datetime

from qdrant_client import QdrantClient

from qdrant_client.models import Distance, VectorParams, PointStruct

from sentence_transformers import SentenceTransformer

import ollama

from db import get_conn


COLLECTION = "knowledge_base"

VECTOR_SIZE = 384


client = QdrantClient(host="localhost", port=6333)

embedder = SentenceTransformer("all-MiniLM-L6-v2")


def ensure_collection():

    existing = [c.name for c in client.get_collections().collections]

    if COLLECTION not in existing:

        client.create_collection(

            collection_name=COLLECTION,

            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)

        )


def add_entry(text, source_conversation_id=None):

    ensure_collection()

    vector = embedder.encode(text).tolist()

    point_id = abs(hash(text + str(datetime.now()))) % (10 ** 9)

    payload = {

        "text": text,

        "saved_at": datetime.now().isoformat(),

        "source_conversation_id": source_conversation_id

    }

    client.upsert(

        collection_name=COLLECTION,

        points=[PointStruct(id=point_id, vector=vector, payload=payload)]

    )


def search(query, k=4):

    ensure_collection()

    vector = embedder.encode(query).tolist()

    results = client.query_points(collection_name=COLLECTION, query=vector, limit=k)

    return [point.payload["text"] for point in results.points]


def summarize_conversation(messages, model):

    transcript = "\n".join(f"{m['sender'].upper()}: {m['content']}" for m in messages)

    prompt = (

        "Read this customer service transcript and produce a short knowledge base entry "

        "that captures the issue and its resolution. Plain text, no headers, 3 to 6 sentences.\n\n"

        + transcript

    )

    response = ollama.chat(

        model=model,

        messages=[{"role": "user", "content": prompt}]

    )

    summary = response["message"]["content"].strip()

    conn = get_conn()

    c = conn.cursor()

    if messages:

        conv_id = messages[0]["conversation_id"]

        c.execute(

            "INSERT INTO kb_candidates (conversation_id, summary, status) VALUES (?, ?, 'pending')",

            (conv_id, summary)

        )

    conn.commit()

    conn.close()

    return summary
