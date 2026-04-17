"""
llm.py – Query Gemini Flash with context retrieved from Pinecone.
"""
import os
from typing import List

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Gemini 1.5 Flash — free tier, fast, powerful
_model = genai.GenerativeModel("gemini-2.0-flash")


SYSTEM_PROMPT = """\
You are an expert assistant that answers questions based strictly on the provided PDF context.
- Answer only from the context below.
- If the answer is not in the context, say "I couldn't find that in the document."
- Be concise, accurate, and helpful.
- Format lists or steps clearly when needed.
"""


def generate_answer(question: str, context_chunks: List[str]) -> str:
    """Generate an answer for the question using retrieved context."""
    context = "\n\n---\n\n".join(context_chunks)
    prompt = f"""{SYSTEM_PROMPT}

CONTEXT FROM PDF:
{context}

USER QUESTION:
{question}

ANSWER:"""

    response = _model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=0.2,
            max_output_tokens=1024,
        ),
    )
    return response.text.strip()
