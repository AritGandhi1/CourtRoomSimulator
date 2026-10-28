import os
import argparse
from pathlib import Path
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from src.utils.rag_loaders import load_statutory_documents, load_case_documents, load_supplementary_documents

def main():
    parser = argparse.ArgumentParser(description="Ingest Legal Documents into ChromaDB")
    parser.add_argument("--db-dir", type=str, default="./chroma_db", help="Directory to save the Chroma database")
    parser.add_argument("--batch-size", type=int, default=5000, help="Batch size for vector ingestion")
    args = parser.parse_args()

    print("Initializing Local Embedding Model (HuggingFace: all-MiniLM-L6-v2)...")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    print(f"Setting up ChromaDB at {args.db_dir}...")
    vector_store = Chroma(
        collection_name="legal_corpus",
        embedding_function=embeddings,
        persist_directory=args.db_dir
    )

    print("\nLoading Statutory Documents from PDFs...")
    statutes = load_statutory_documents("bare_acts")
    print(f"Loaded {len(statutes)} section-aware statutory documents.")

    # IT Act / Evidence Act summaries used by the simulator (issue C2)
    supplementary = load_supplementary_documents(Path("knowledge_base") / "supplementary_authorities.json")
    statutes.extend(supplementary)
    print(f"Added {len(supplementary)} supplementary authorities from knowledge_base/.")

    print("\nLoading Case Law Documents from Manifests...")
    manifests = ["manifest_taxation.json", "manifest_corporate.json", "manifest_constitutional.json"]
    cases = []
    for m in manifests:
        manifest_path = Path("sc_filtered") / m
        if manifest_path.exists():
            print(f"  - Reading {m}...")
            docs = load_case_documents(manifest_path, group_size=2)
            cases.extend(docs)
    
    print(f"Loaded {len(cases)} case law chunks.")

    all_docs = statutes + cases
    total_docs = len(all_docs)
    
    print(f"\nStarting Vector Ingestion for {total_docs} total documents...")
    
    for i in range(0, total_docs, args.batch_size):
        batch = all_docs[i:i + args.batch_size]
        print(f"  -> Ingesting batch {i} to {min(i + args.batch_size, total_docs)}...")
        vector_store.add_documents(batch)
        
    print("\nVector Database build complete! The RAG system is ready to be queried.")

if __name__ == "__main__":
    main()

