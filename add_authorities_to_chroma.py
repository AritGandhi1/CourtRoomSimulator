"""Add the IT Act / Evidence Act summaries (knowledge_base/) to an existing chroma_db without a full rebuild.

    uv run python add_authorities_to_chroma.py --db-dir ./chroma_db

Safe to run twice: documents are keyed by their authority id, so a second run overwrites them.
"""

import argparse
from pathlib import Path

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from src.utils.rag_loaders import load_supplementary_documents


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-dir", default="./chroma_db")
    parser.add_argument("--file", default=str(Path("knowledge_base") / "supplementary_authorities.json"))
    args = parser.parse_args()

    if not Path(args.db_dir).exists():
        raise SystemExit(f"No ChromaDB at {args.db_dir}. Copy your friend's chroma_db folder here first.")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    store = Chroma(collection_name="legal_corpus", embedding_function=embeddings, persist_directory=args.db_dir)
    docs = load_supplementary_documents(args.file)
    store.add_documents(docs, ids=[f"supp::{d.metadata['authority_id']}" for d in docs])
    print(f"Added {len(docs)} authorities to {args.db_dir}.")


if __name__ == "__main__":
    main()
