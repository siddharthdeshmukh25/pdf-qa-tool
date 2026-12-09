# PDF Q&A CLI Tool

A lightweight command-line tool that answers questions over a local PDF using dense vector retrieval and Groq's LLM inference API, with OpenAI GPT-OSS 120B as the default model.

## Setup & Usage

1. **Clone the repository and create a virtual environment:**
   ```bash
   git clone <your-repo-url>
   cd doc-qa-cli
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your Groq API key:**
   ```bash
   cp .env.example .env
   # Add your GROQ_API_KEY inside .env
   ```

4. **Run the CLI:**
   ```bash
   python ask_pdf.py sample.pdf   # python ask_pdf.py "Mastery by Robert Greene.pdf"
   ```
   Optional flags:
   - `--model`: Switch Groq model (default: `openai/gpt-oss-120b`)
   - `--top-k`: Number of retrieved chunks passed to the LLM (default: `4`)

### Windows quick start

Double-click `run.bat`, then enter the PDF path when prompted. You can also drag a PDF file onto `run.bat`. The script creates the virtual environment, installs the required libraries, checks `GROQ_API_KEY` in `.env`, and starts the CLI. If the key is missing, add it to `.env` and run `run.bat` again.

## Design Choices

- **Pure Python PDF Parsing (`pypdf`):** Chosen over heavier OCR/C-binding libraries so the tool installs cleanly across platforms without system-level dependencies.
- **Page-Scoped Sliding Window Chunking:** Text is chunked per page (`600` chars with `100` char overlap) rather than across the entire document at once. This preserves exact page numbers for source citations while preventing sentences at chunk boundaries from losing context.
- **Local Embeddings + NumPy Dot Product:** Uses `all-MiniLM-L6-v2` with normalized vectors and a direct `numpy` dot product instead of a standalone vector database (like Chroma or Pinecone). For single-PDF workloads, in-memory NumPy search is instant and avoids unnecessary infrastructure overhead.
- **Low-Temperature Grounded Prompting:** Set `temperature=0.1` and explicitly instructed the model to decline answering when context is missing to minimize hallucinations.

## Known Failure Case

**Document-Wide / Multi-Hop Aggregation Questions:**  
If a user asks a global question such as *"Summarize the entire document"* or *"Compare the revenue numbers mentioned on page 2 with the projections on page 14"*, the tool fails or gives an incomplete answer. Because retrieval relies purely on top-k local semantic similarity (`k=4`), it only fetches fragments most similar to the query phrasing rather than synthesizing across distant sections of the PDF.
