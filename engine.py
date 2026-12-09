import os
import re
import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from groq import Groq


class PDFQueryEngine:
    def __init__(self, embed_model_name: str = "all-MiniLM-L6-v2", llm_model: str = "openai/gpt-oss-120b"):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY is missing. Set it in your environment or .env file.")

        self.client = Groq(api_key=api_key)
        self.llm_model = llm_model
        self.embedder = SentenceTransformer(embed_model_name)
        self.chunks = []
        self.embeddings = None
        self.page_texts = {}
        self.total_pages = 0
        self.last_answer = None
        self.last_context = None
        self.last_pages = []

    def load_pdf(self, pdf_path: str, chunk_size: int = 600, overlap: int = 100):
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"Could not find file: {pdf_path}")

        reader = PdfReader(pdf_path)
        self.chunks = []
        self.page_texts = {}
        self.total_pages = len(reader.pages)

        for page_idx, page in enumerate(reader.pages, start=1):
            raw_text = page.extract_text() or ""
            clean_text = " ".join(raw_text.split())
            self.page_texts[page_idx] = clean_text
            if not clean_text:
                continue

            # Sliding window chunking per page to preserve page citations
            start = 0
            while start < len(clean_text):
                end = start + chunk_size
                piece = clean_text[start:end]
                self.chunks.append({
                    "page": page_idx,
                    "text": piece
                })
                start += chunk_size - overlap

        if not self.chunks:
            raise ValueError("No readable text found in the PDF. It might be a scanned image.")

        texts = [c["text"] for c in self.chunks]
        self.embeddings = self.embedder.encode(texts, normalize_embeddings=True)

    def retrieve(self, query: str, top_k: int = 4):
        query_vec = self.embedder.encode([query], normalize_embeddings=True)[0]
        # Dot product works as cosine similarity since vectors are normalized
        scores = np.dot(self.embeddings, query_vec)
        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            results.append({
                "page": self.chunks[idx]["page"],
                "text": self.chunks[idx]["text"],
                "score": float(scores[idx])
            })
        return results

    def answer(self, query: str, top_k: int = 4) -> tuple[str, list[int]]:
        normalized_query = query.lower()

        # Page-count questions need no semantic search or LLM call.
        page_count_question = (
            re.search(r"\b(how many|number of|total)\s+pages?\b", normalized_query)
            or re.search(r"\b(pages?|पन्ने|पेज)\b.*\b(kitne|कितने|कितना|total|number)\b", normalized_query)
            or re.search(r"\b(kitne|कितने|कितना)\b.*\b(pages?|पन्ने|पेज)\b", normalized_query)
        )
        if page_count_question:
            return f"Is PDF mein kul {self.total_pages} pages hain.", []

        # Explicit page lookups should use that exact PDF page, not similarity search.
        page_match = re.search(
            r"(?:\bpage\s*(?:number\s*)?(\d+)\b|\b(\d+)\s*(?:st|nd|rd|th)?\s*(?:page|pe|par)\b|\bपेज\s*(\d+)\b|\b(\d+)\s*(?:पेज|पन्ने)\b)",
            normalized_query,
        )
        requested_page = next((int(group) for group in page_match.groups() if group), None) if page_match else None

        if requested_page is not None:
            if requested_page < 1 or requested_page > self.total_pages:
                return f"PDF mein sirf {self.total_pages} pages hain; page {requested_page} nahi hai.", []
            page_text = self.page_texts.get(requested_page, "")
            if not page_text:
                return f"PDF ke page {requested_page} se readable text nahi milaa.", [requested_page]
            matches = [{"page": requested_page, "text": page_text}]
        elif (
            self.last_answer
            and re.search(r"\b(hindi|hinglish|samjha|samjhao|explain|meaning|matlab|simple)\b|हिंदी|समझा", normalized_query)
        ):
            matches = self.last_context
        else:
            matches = self.retrieve(query, top_k=top_k)

        context_blocks = [f"[Page {m['page']}]: {m['text']}" for m in matches]
        context_str = "\n\n".join(context_blocks)
        cited_pages = sorted(list({m["page"] for m in matches}))

        system_prompt = (
            "You are a precise document assistant. Answer the user's question using ONLY "
            "the provided document excerpts. Keep the answer concise and factual. "
            "Reply in the same language as the user's question; if they use Hindi or Hinglish, "
            "answer naturally in Hindi/Hinglish. For a request to explain a page, summarize "
            "the supplied page clearly and simply. "
            "If the answer is not present in the excerpts, reply with: "
            "'I cannot find that information in the provided document.'"
        )

        if self.last_answer and matches is self.last_context:
            user_prompt = (
                f"Document excerpts:\n{context_str}\n\n"
                f"Previous answer: {self.last_answer}\n\n"
                f"The user is asking a follow-up about that answer: {query}"
            )
        else:
            user_prompt = f"Context:\n{context_str}\n\nQuestion: {query}"

        response = self.client.chat.completions.create(
            model=self.llm_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,
            max_tokens=512
        )

        reply = response.choices[0].message.content.strip()
        self.last_answer = reply
        self.last_context = matches
        self.last_pages = cited_pages
        return reply, cited_pages
