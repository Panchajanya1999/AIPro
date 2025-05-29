# Improvements for system/chromaDB.py

import os
import chromadb
from chromadb.utils import embedding_functions
import logging
from typing import Optional, List, Tuple, Dict
import time
from functools import wraps

logger = logging.getLogger(__name__)

def retry_on_error(max_retries=3, delay=1.0):
    """Decorator for retrying database operations"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    logger.warning(f"{func.__name__} attempt {attempt + 1} failed: {e}")
                    if attempt < max_retries - 1:
                        time.sleep(delay * (attempt + 1))
            logger.error(f"{func.__name__} failed after {max_retries} attempts")
            raise last_error
        return wrapper
    return decorator

class ChromaDBManager:
    """Singleton manager for ChromaDB connections"""
    _instance = None
    _client = None
    _collections = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._client is None:
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize ChromaDB client with error handling"""
        try:
            # Ensure directories exist
            db_path = "./databases/chroma_db"
            os.makedirs(db_path, exist_ok=True)
            
            self._client = chromadb.PersistentClient(path=db_path)
            logger.info("ChromaDB client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB client: {e}")
            raise
    
    @retry_on_error(max_retries=3)
    def get_or_create_collection(self, name: str, embedding_function=None):
        """Get or create a collection with caching"""
        if name in self._collections:
            return self._collections[name]
        
        if embedding_function is None:
            embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2"
            )
        
        try:
            collection = self._client.get_or_create_collection(
                name=name,
                embedding_function=embedding_function,
                metadata={"hnsw:space": "cosine"}
            )
            self._collections[name] = collection
            return collection
        except Exception as e:
            logger.error(f"Failed to get/create collection {name}: {e}")
            raise
    
    def close(self):
        """Close the ChromaDB client connection"""
        if self._client:
            try:
                # ChromaDB doesn't have explicit close, but we can clear caches
                self._collections.clear()
                logger.info("ChromaDB manager closed")
            except Exception as e:
                logger.error(f"Error closing ChromaDB manager: {e}")

# Update existing functions to use the manager
db_manager = ChromaDBManager()

@retry_on_error(max_retries=2)
def setup_chromadb():
    """Initialize ChromaDB client and collections using manager"""
    try:
        standard_questions_collection = db_manager.get_or_create_collection("standard_questions")
        candidate_responses_collection = db_manager.get_or_create_collection("candidate_responses")
        
        return db_manager._client, standard_questions_collection, candidate_responses_collection
    except Exception as e:
        logger.error(f"Failed to setup ChromaDB: {e}")
        # Return None values to allow graceful degradation
        return None, None, None

@retry_on_error(max_retries=2)
def add_standard_questions(collection, job_title: str, questions: List[str]) -> bool:
    """Add standard questions with better error handling"""
    if not collection or not questions:
        return False
    
    try:
        # Validate and clean questions
        valid_questions = []
        for q in questions:
            if isinstance(q, str) and len(q.strip()) > 10:
                valid_questions.append(q.strip())
        
        if not valid_questions:
            logger.warning("No valid questions to add")
            return False
        
        # Generate unique IDs
        existing_count = collection.count()
        ids = [f"q_{job_title}_{existing_count + i}" for i in range(len(valid_questions))]
        
        collection.add(
            documents=valid_questions,
            ids=ids,
            metadatas=[{"job_title": job_title, "timestamp": time.time()} for _ in valid_questions]
        )
        logger.info(f"Added {len(valid_questions)} questions for {job_title}")
        return True
    except Exception as e:
        logger.error(f"Error adding questions to database: {e}")
        return False

@retry_on_error(max_retries=2)
def find_relevant_questions(collection, job_description: str, resume_text: str, n: int = 5) -> List[str]:
    """Find relevant questions with fallback"""
    if not collection:
        logger.warning("No collection available for finding questions")
        return []
    
    try:
        # Limit query text length to avoid issues
        query = f"Job: {job_description[:500]}. Resume: {resume_text[:500]}"
        
        results = collection.query(
            query_texts=[query],
            n_results=min(n, collection.count() or n)  # Don't query more than available
        )
        
        if results and results.get("documents") and len(results["documents"]) > 0:
            return results["documents"][0]
        return []
    except Exception as e:
        logger.error(f"Error finding relevant questions: {e}")
        return []
