"""
app.py – Flask backend for the PDF Chatbot.
"""
import os
import time
import threading
from pathlib import Path

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from pdf_processor import process_pdf
from vector_store import upsert_chunks, query_index, clear_index
from llm import generate_answer

load_dotenv()

# ── Flask setup ────────────────────────────────────────────────────────────────
BASE_DIR      = Path(__file__).parent
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB max upload

ALLOWED_EXT = {"pdf"}

# In-memory state
state = {
    "pdf_ready": False,
    "current_filename": None,
}

# ── Helpers ────────────────────────────────────────────────────────────────────

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def _cleanup_upload(filepath: str) -> None:
    """Delete local temp file after a delay."""
    time.sleep(5)
    try:
        os.remove(filepath)
    except FileNotFoundError:
        pass


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload_pdf():
    """Receive a PDF, clear old Pinecone data, embed & store new chunks."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided."}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Only PDF files are accepted."}), 400

    filename  = secure_filename(file.filename)
    filepath  = str(UPLOAD_FOLDER / filename)
    file.save(filepath)

    try:
        # Clear previous vectors whenever a new PDF is uploaded
        clear_index()
        state["pdf_ready"] = False

        # Process PDF
        chunks = process_pdf(filepath)
        if not chunks:
            return jsonify({"error": "Could not extract text from the PDF."}), 422

        # Upsert embeddings
        num_vectors = upsert_chunks(chunks)

        state["pdf_ready"]        = True
        state["current_filename"] = filename

        # Remove local file in background
        threading.Thread(target=_cleanup_upload, args=(filepath,), daemon=True).start()

        return jsonify({
            "message":   f"'{filename}' processed successfully.",
            "chunks":    len(chunks),
            "vectors":   num_vectors,
        })

    except Exception as exc:
        state["pdf_ready"] = False
        return jsonify({"error": str(exc)}), 500


@app.route("/chat", methods=["POST"])
def chat():
    """Answer a user question using RAG pipeline."""
    if not state["pdf_ready"]:
        return jsonify({"error": "Please upload a PDF first."}), 400

    data     = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Question cannot be empty."}), 400

    try:
        # Retrieve relevant chunks
        context_chunks = query_index(question, top_k=5)
        if not context_chunks:
            return jsonify({"answer": "I couldn't find relevant content in the document."})

        # Generate answer
        answer = generate_answer(question, context_chunks)
        return jsonify({"answer": answer})

    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/status", methods=["GET"])
def status():
    return jsonify({
        "ready":    state["pdf_ready"],
        "filename": state["current_filename"],
    })


@app.route("/clear", methods=["POST"])
def clear():
    """Manually clear all Pinecone vectors."""
    try:
        clear_index()
        state["pdf_ready"]        = False
        state["current_filename"] = None
        return jsonify({"message": "Cleared successfully."})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
