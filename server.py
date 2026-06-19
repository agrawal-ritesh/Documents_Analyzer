"""
================================================================
  DOCUMENT Q&A  -  Web App
================================================================
A small web server that wraps the RAG agent in a browser UI.
  - Users open a page, upload their own PDF/TXT, ask questions.
  - The NVIDIA key can be baked in (set NVIDIA_API_KEY) OR typed
    by the user in the page.

Run it:   python server.py
Then open: http://localhost:8000
================================================================
"""

import os
import json
import math
import io
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pypdf import PdfReader
from openai import OpenAI

EMBED_MODEL = "nvidia/nv-embedqa-e5-v5"
CHAT_MODEL = "meta/llama-3.1-8b-instruct"
NVIDIA_URL = "https://integrate.api.nvidia.com/v1"

# Server-side cabinet: { session_id: [ {text, source, vector}, ... ] }
# Kept in memory so each browser visitor has their own private set.
CABINETS = {}


def get_client(user_key):
    # Prefer the key the user typed; fall back to a baked-in env key.
    key = user_key or os.environ.get("NVIDIA_API_KEY")
    if not key:
        return None
    return OpenAI(base_url=NVIDIA_URL, api_key=key)


def embed(client, texts, input_type):
    resp = client.embeddings.create(
        model=EMBED_MODEL,
        input=texts,
        encoding_format="float",
        extra_body={"input_type": input_type, "truncate": "END"},
    )
    return [d.embedding for d in resp.data]


def chunk_text(text, size=800, overlap=150):
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return [c.strip() for c in chunks if c.strip()]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb + 1e-9)


def extract_text(filename, raw_bytes):
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    return raw_bytes.decode("utf-8", errors="ignore")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length) or "{}")

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            with open(os.path.join(os.path.dirname(__file__), "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        else:
            self._send(404, json.dumps({"error": "Not found"}))

    def do_POST(self):
        try:
            if self.path == "/api/upload":
                self.handle_upload()
            elif self.path == "/api/ask":
                self.handle_ask()
            elif self.path == "/api/reset":
                body = self._json_body()
                CABINETS.pop(body.get("session", ""), None)
                self._send(200, json.dumps({"ok": True}))
            else:
                self._send(404, json.dumps({"error": "Not found"}))
        except Exception as e:
            self._send(200, json.dumps({"error": str(e)}))

    def handle_upload(self):
        body = self._json_body()
        session = body.get("session", "")
        user_key = body.get("key", "")
        filename = body.get("filename", "file")
        import base64
        raw = base64.b64decode(body.get("data", ""))

        client = get_client(user_key)
        if client is None:
            self._send(200, json.dumps({"error": "No NVIDIA API key. Paste one or set it on the server."}))
            return

        text = extract_text(filename, raw)
        if len(text.strip()) < 10:
            self._send(200, json.dumps({"error": "Couldn't read text from that file. If it's a scanned PDF, it has no selectable text."}))
            return

        chunks = chunk_text(text)
        vectors = []
        for i in range(0, len(chunks), 50):
            vectors.extend(embed(client, chunks[i:i + 50], "passage"))

        cab = CABINETS.setdefault(session, [])
        for chunk, vec in zip(chunks, vectors):
            cab.append({"text": chunk, "source": filename, "vector": vec})

        docs = sorted({item["source"] for item in cab})
        self._send(200, json.dumps({
            "ok": True,
            "chunks_added": len(chunks),
            "documents": docs,
            "total_chunks": len(cab),
        }))

    def handle_ask(self):
        body = self._json_body()
        session = body.get("session", "")
        user_key = body.get("key", "")
        question = body.get("question", "").strip()

        client = get_client(user_key)
        if client is None:
            self._send(200, json.dumps({"error": "No NVIDIA API key."}))
            return

        cab = CABINETS.get(session, [])
        if not cab:
            self._send(200, json.dumps({"error": "No documents yet. Upload a file first."}))
            return

        qvec = embed(client, [question], "query")[0]
        scored = sorted(cab, key=lambda it: cosine(qvec, it["vector"]), reverse=True)
        top = scored[:4]
        context = "\n\n---\n\n".join(it["text"] for it in top)

        prompt = (
            "Answer the question using ONLY the context below. "
            'If the answer isn\'t in the context, say '
            '"I don\'t find that in your documents."\n\n'
            f"Context:\n{context}\n\nQuestion: {question}"
        )
        resp = client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000,
            temperature=0.2,
        )
        answer = resp.choices[0].message.content
        sources = sorted({it["source"] for it in top})
        self._send(200, json.dumps({"answer": answer, "sources": sources}))


if __name__ == "__main__":
    port = 8000
    print(f"\n  Document Q&A is running!")
    print(f"  Open your browser to:  http://localhost:{port}\n")
    print("  (Press Ctrl+C here to stop the server.)\n")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
