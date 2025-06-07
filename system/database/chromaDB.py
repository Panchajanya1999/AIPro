import os

import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ChromaDB configuration from environment variables
CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "./databases/chroma_db")
CHROMA_EMBEDDING_MODEL = os.getenv("CHROMA_EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHROMA_SIMILARITY_SPACE = os.getenv("CHROMA_SIMILARITY_SPACE", "cosine")


def setup_chromadb():
    """Initialize ChromaDB client and collections."""
    # Ensure directories exist
    db_dir = os.path.dirname(CHROMA_DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
    if not os.path.exists(CHROMA_DB_PATH):
        os.makedirs(CHROMA_DB_PATH)

    # Initialize client
    client = chromadb.PersistentClient(path=CHROMA_DB_PATH)

    # Set up embedding function (uses sentence-transformers by default)
    embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=CHROMA_EMBEDDING_MODEL  # You could use this or another model
    )

    # Create collections for different types of data
    standard_questions_collection = client.get_or_create_collection(
        name="standard_questions",
        embedding_function=embedding_function,
        metadata={"hnsw:space": CHROMA_SIMILARITY_SPACE},  # Using cosine similarity
    )

    candidate_responses_collection = client.get_or_create_collection(
        name="candidate_responses", embedding_function=embedding_function
    )

    return client, standard_questions_collection, candidate_responses_collection


def add_standard_questions(collection, job_title, questions):
    """Add standard questions for a job role to the database."""
    if not questions:
        return

    try:
        collection.add(
            documents=questions,
            ids=[f"q_{job_title}_{i}" for i in range(len(questions))],
            metadatas=[{"job_title": job_title} for _ in questions],
        )
        return True
    except Exception as e:
        print(f"Error adding questions to database: {e}")
        return False


def find_relevant_questions(collection, job_description, resume_text, n=5):
    """Find relevant questions based on job description and resume."""
    try:
        query = f"Job: {job_description}. Resume: {resume_text}"
        results = collection.query(query_texts=[query], n_results=n)
        return (
            results["documents"][0]
            if results["documents"] and len(results["documents"]) > 0
            else []
        )
    except Exception as e:
        print(f"Error finding relevant questions: {e}")
        return []


def store_candidate_response(
    collection, question, response, grade, candidate_id, metadata=None
):
    """Store a candidate's response and its grade.

    Args:
        collection: ChromaDB collection
        question: Question text
        response: Candidate's response
        grade: Grade assigned
        candidate_id: Candidate identifier
        metadata: Additional metadata dict (optional)

    Returns:
        True if successful, False otherwise
    """
    try:
        # Base metadata
        response_metadata = {
            "question": question,
            "grade": grade,
            "candidate_id": candidate_id,
        }

        # Merge additional metadata if provided
        if metadata:
            response_metadata.update(metadata)

        collection.add(
            documents=[response],
            ids=[f"resp_{candidate_id}_{collection.count()}"],
            metadatas=[response_metadata],
        )
        return True
    except Exception as e:
        print(f"Error storing candidate response: {e}")
        return False


def find_similar_responses(
    collection, response, min_grade=8, n=3, include_follow_ups=True
):
    """Find high-quality responses similar to the given response.

    Args:
        collection: ChromaDB collection
        response: Response to compare
        min_grade: Minimum grade threshold
        n: Number of results to return
        include_follow_ups: Whether to include follow-up responses

    Returns:
        Tuple of (documents, metadatas)
    """
    try:
        # Build where clause
        where_clause = {"grade": {"$gte": min_grade}}

        # Optionally filter out follow-ups
        if not include_follow_ups:
            where_clause["$or"] = [
                {"is_follow_up": {"$eq": False}},
                {"is_follow_up": {"$exists": False}},  # For backward compatibility
            ]

        results = collection.query(
            query_texts=[response], n_results=n, where=where_clause
        )

        if results["documents"] and len(results["documents"]) > 0:
            return results["documents"][0], results["metadatas"][0]
        else:
            return [], []
    except Exception as e:
        print(f"Error finding similar responses: {e}")
        return [], []


def get_chromadb_stats():
    """Get statistics about ChromaDB collections."""
    client, questions_collection, responses_collection = setup_chromadb()
    stats = {
        "standard_questions_count": questions_collection.count(),
        "candidate_responses_count": responses_collection.count(),
    }
    return stats


def find_similar_candidates(collection, combined_responses, n=3):
    """Find candidates with similar response patterns."""
    try:
        results = collection.query(
            query_texts=[combined_responses], n_results=n, include=["metadatas"]
        )

        # Extract unique candidate IDs
        candidate_ids = set()
        if results["metadatas"] and len(results["metadatas"]) > 0:
            for metadata in results["metadatas"][0]:
                if "candidate_id" in metadata:
                    candidate_ids.add(metadata["candidate_id"])

        return list(candidate_ids)
    except Exception as e:
        print(f"Error finding similar candidates: {e}")
        return []
