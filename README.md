# 📄 PDF Q&A Assistant — RAG with Pinecone + Gemini

A Retrieval-Augmented Generation (RAG) app that lets you upload a PDF and ask questions about it. Built with **Pinecone** for vector search, **BAAI/bge-base-en** for embeddings, and **Gemini 2.0 Flash** for answer generation.

---

## 🧠 Tech Stack

| Layer | Tool |
|---|---|
| Embeddings | `BAAI/bge-base-en` via SentenceTransformers (FREE, 768-dim) |
| Vector DB | Pinecone |
| LLM | Gemini 2.0 Flash (Google Generative AI) |
| PDF Parsing | PyMuPDF / pdfplumber |
| Language | Python 3.10+ |

---

## 🔄 How It Works

```
Upload PDF
   ↓
Extract text (pypdf) → Chunk into 800-char segments
   ↓
Embed chunks (BAAI/bge-base-en-sentence transformer, 768-dim)
   ↓
Upsert vectors into Pinecone (cosine similarity index)
   ↓
User asks a question
   ↓
Embed question → Query Pinecone (top-5 chunks)
   ↓
Pass [question + context] → Gemini-2.0-flash
   ↓
Stream answer back to user
```

---

## 🚀 Models Used (All Free)

| Purpose    | Model                          |
|------------|-------------------------------|
| Embeddings | `text-embedding-004` (768-dim) |
| LLM        | `gemini-1.5-flash`             |

---


## 🚀 Getting Started

### 1. Clone the Repository

git clone https://github.com/Shreyas-Patil-01/<your-repo-name>.git
cd <your-repo-name>

### 2. Create a Virtual Environment

python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate

### 3. Install Dependencies

pip install -r requirements.txt

### 4. Set Up Environment Variables

Copy the example env file and fill in your real keys:

cp .env.example .env

Then edit `.env`:

GEMINI_API_KEY=your_actual_gemini_key
PINECONE_API_KEY=your_actual_pinecone_key
PINECONE_INDEX_NAME=your_index_name

### 5. Run the App

python main.py

Open **http://localhost:5000** in your browser.

---

## 🗂 Project Structure

```
pdf-chatbot/
├── app.py               ← Flask server (routes)
├── pdf_processor.py     ← PDF text extraction & chunking
├── vector_store.py      ← Pinecone upsert / query + Gemini embeddings
├── llm.py               ← Gemini Flash answer generation
├── requirements.txt
├── .env                 ← API keys (never commit this)
├── uploads/             ← Temp PDF storage (auto-cleared)
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/
    └── index.html
```

---

---

## 🧹 Data Cleanup

- **On new PDF upload** — old Pinecone vectors are automatically deleted before new ones are stored.
- **On tab close / navigate away** — `navigator.sendBeacon('/clear')` fires and clears Pinecone.
- **Manual** — click **"Change PDF"** in the sidebar.

---

## 📝 API Endpoints

| Method | Route     | Description                        |
|--------|-----------|------------------------------------|
| GET    | `/`       | Serve the frontend                 |
| POST   | `/upload` | Upload & process PDF               |
| POST   | `/chat`   | Ask a question (JSON `{question}`) |
| GET    | `/status` | Check if PDF is ready              |
| POST   | `/clear`  | Clear Pinecone vectors             |

## 🙋 Author

**Shreyas Patil**  
GitHub: [@Shreyas-Patil-01](https://github.com/Shreyas-Patil-01)
