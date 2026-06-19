# Ask Your Documents 📄🔍

A personal document Q&A app built with **RAG (Retrieval-Augmented Generation)**.
Upload a PDF or text file, ask a question, and get an answer grounded only in
your documents — if the answer isn't in your files, it says so instead of making
something up.

Powered by NVIDIA's free hosted models. Runs locally in your browser.

![App screenshot](screenshot.png)

## What is RAG?

Large language models know a lot about the world but nothing about *your* files.
RAG fixes that with a simple pipeline:

1. **Load** — read text out of your PDF/notes
2. **Chunk** — split it into small pieces
3. **Embed** — turn each piece into a "meaning vector" (a list of numbers)
4. **Retrieve** — find the pieces closest in meaning to your question
5. **Generate** — the model answers using only those retrieved pieces

This project implements all five steps from scratch — including the similarity
search — so the mechanics are visible, not hidden inside a library.

## Features

- Upload your own PDF or `.txt` files
- Ask questions in plain language
- Answers cite which document they came from
- Honest "I don't find that in your documents" when the answer isn't there
- Each browser session keeps its documents private
- Free to run (uses NVIDIA's free API tier)

## Tech

- **Backend:** Python (standard library HTTP server)
- **Embeddings & LLM:** NVIDIA NIM (nv-embedqa-e5-v5, llama-3.1-8b-instruct)
- **Storage:** lightweight in-memory vector store with cosine similarity
- **Frontend:** plain HTML/CSS/JS (no framework)

## Run it locally

You'll need Python 3.10+ (https://www.python.org/downloads/) and a free
NVIDIA API key from build.nvidia.com.

    # 1. Clone this repo
    git clone https://github.com/YOUR-USERNAME/ask-your-documents.git
    cd ask-your-documents

    # 2. Set up the environment
    python3 -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt

    # 3. Start the app
    python server.py

Then open http://localhost:8000 in your browser, paste your NVIDIA key,
upload a file, and ask away.

### Optional: skip pasting the key each time

Copy `.env.example` to `.env` and add your key, or set it in your shell:

    export NVIDIA_API_KEY="nvapi-your-key-here"   # Windows: set NVIDIA_API_KEY=...

## Project structure

    server.py          web server + RAG engine
    index.html         the browser interface
    requirements.txt   Python dependencies
    .env.example       template for your API key (never commit the real .env)

## Security notes

- Your API key is **never** stored in the code. It's read from the environment
  or entered in the browser at runtime.
- `.gitignore` blocks `.env`, the virtual environment, and `cabinet.json`
  (which can contain text from private documents) from being committed.
- Uploaded documents stay in memory per browser session and aren't persisted
  to disk by default.

## License

MIT — feel free to learn from and build on this.
