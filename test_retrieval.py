import sys
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

def main():
    print("🚀 Loading Embedding Model...")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    print("📁 Connecting to ChromaDB...")
    try:
        vector_store = Chroma(
            collection_name="legal_corpus",
            embedding_function=embeddings,
            persist_directory="./chroma_db"
        )
    except Exception as e:
        print(f"Error loading database: {e}")
        sys.exit(1)
    
    queries = [
        "What happens when a cheque bounces due to insufficient funds under Section 138 of the Negotiable Instruments Act?",
        "Can a writ petition be filed under Article 32 for violation of fundamental rights?"
    ]
    
    for query in queries:
        print(f"\n=======================================================")
        print(f"🔎 [TEST QUERY]: {query}")
        print(f"=======================================================\n")
        
        results = vector_store.similarity_search(query, k=4)
        
        for i, doc in enumerate(results, 1):
            domain = doc.metadata.get("domain", "Unknown")
            is_statute = "act_name" in doc.metadata
            doc_type = "📜 STATUTE (LAW)" if is_statute else "⚖️ CASE LAW (JUDGMENT)"
            
            print(f"--- Result {i} : {doc_type} ---")
            print(f"Domain: {domain}")
            if is_statute:
                print(f"Act: {doc.metadata.get('act_name')} | Section: {doc.metadata.get('section')}")
            else:
                print(f"Case ID: {doc.metadata.get('case_id')} | Year: {doc.metadata.get('year')}")
            
            # Print a snippet of the content
            snippet = doc.page_content[:350].replace('\n', ' ')
            print(f"\nExcerpt: \"{snippet}...\"")
            print("-" * 60 + "\n")

if __name__ == "__main__":
    main()

