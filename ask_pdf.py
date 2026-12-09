import argparse
import sys
from dotenv import load_dotenv
from engine import PDFQueryEngine


def main():
    load_dotenv()

    parser = argparse.ArgumentParser(description="Ask questions over a PDF document via CLI.")
    parser.add_argument("pdf", help="Path to the PDF file")
    parser.add_argument(
        "--model",
        default="openai/gpt-oss-120b",
        help="Groq model name (default: openai/gpt-oss-120b)"
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=4,
        help="Number of text chunks to retrieve per query (default: 4)"
    )
    args = parser.parse_args()

    print(f"Using Groq model: {args.model}")
    print(f"Loading '{args.pdf}' and building index...")
    try:
        engine = PDFQueryEngine(llm_model=args.model)
        engine.load_pdf(args.pdf)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Ready! Indexed {len(engine.chunks)} chunks. Type 'exit' or 'quit' to stop.\n")

    while True:
        try:
            question = input("Ask > ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        if not question:
            continue
        if question.lower() in {"exit", "quit"}:
            break

        try:
            reply, pages = engine.answer(question, top_k=args.top_k)
            print(f"\nAnswer: {reply}")
            if pages:
                page_refs = ", ".join(str(p) for p in pages)
                print(f"Sources: Page(s) {page_refs}\n")
            else:
                print()
        except Exception as e:
            print(f"\nFailed to generate answer: {e}\n")


if __name__ == "__main__":
    main()
