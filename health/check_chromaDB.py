import os
import sys
import chromadb
from chromadb.utils import embedding_functions

def setup_chromadb():
    """Initialize ChromaDB client and collections."""
    # Ensure directories exist
    if not os.path.exists("../databases"):
        os.makedirs("../databases")
    if not os.path.exists("../databases/chroma_db"):
        os.makedirs("../databases/chroma_db")
    
    # Initialize client
    client = chromadb.PersistentClient(path="../databases/chroma_db")
    
    # Set up embedding function
    embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
    
    # Get collections
    standard_questions_collection = client.get_or_create_collection(
        name="standard_questions",
        embedding_function=embedding_function
    )
    
    candidate_responses_collection = client.get_or_create_collection(
        name="candidate_responses",
        embedding_function=embedding_function
    )
    
    return client, standard_questions_collection, candidate_responses_collection

def get_collection_details(collection):
    """Get detailed information about a collection."""
    count = collection.count()
    
    # Get sample items if collection is not empty
    sample_items = []
    if count > 0:
        try:
            # Get IDs of the first few items
            sample_ids = collection.get(limit=3)["ids"]
            # Get details of these items
            if sample_ids:
                sample_items = collection.get(ids=sample_ids)
        except Exception as e:
            print(f"Error getting sample items: {e}")
    
    return {
        "count": count,
        "sample_items": sample_items
    }

def main():
    """Display information about ChromaDB collections."""
    try:
        client, questions_collection, responses_collection = setup_chromadb()
        
        # Get all collections
        collections = client.list_collections()
        collection_names = [c.name for c in collections]
        
        print("\n===== ChromaDB Database Status =====")
        print(f"Database path: ../databases/chroma_db")
        print(f"Collections found: {', '.join(collection_names)}")
        
        # Questions collection details
        q_details = get_collection_details(questions_collection)
        print(f"\n----- Standard Questions Collection -----")
        print(f"Total questions stored: {q_details['count']}")
        
        if q_details['count'] > 0 and q_details['sample_items']:
            print("\nSample Questions:")
            for i, doc in enumerate(q_details['sample_items']['documents'][:3], 1):
                print(f"{i}. {doc[:100]}..." if len(doc) > 100 else f"{i}. {doc}")
        
        # Responses collection details
        r_details = get_collection_details(responses_collection)
        print(f"\n----- Candidate Responses Collection -----")
        print(f"Total responses stored: {r_details['count']}")
        
        if r_details['count'] > 0 and r_details['sample_items']:
            print("\nSample Responses:")
            for i, doc in enumerate(r_details['sample_items']['documents'][:3], 1):
                print(f"{i}. {doc[:100]}..." if len(doc) > 100 else f"{i}. {doc}")
            
            print("\nSample Metadata:")
            for i, meta in enumerate(r_details['sample_items']['metadatas'][:3], 1):
                print(f"{i}. {meta}")
        
        # Calculate approximate storage size
        db_path = "./databases/chroma_db"
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(db_path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                total_size += os.path.getsize(fp)
        
        print(f"\nApproximate storage size: {total_size / (1024*1024):.2f} MB")
        
    except Exception as e:
        print(f"Error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

