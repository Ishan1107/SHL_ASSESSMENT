"""
Vector Database Service using FAISS

Handles storage and retrieval of assessment embeddings for semantic search.
FAISS is faster and has better Apple Silicon support than ChromaDB.
"""
import faiss
import numpy as np
from typing import List, Dict, Any, Optional
import os
import json
import pickle

from app.services.embeddings import get_embedding_service


class VectorDBService:
    """Service for managing assessment embeddings in FAISS"""
    
    def __init__(self, persist_directory: str = "data/faiss_db"):
        """
        Initialize FAISS index.
        
        Args:
            persist_directory: Directory to persist the index
        """
        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)
        
        self.embedding_service = get_embedding_service()
        self.dimension = self.embedding_service.get_dimension()
        
        # File paths
        self.index_path = os.path.join(persist_directory, "index.faiss")
        self.metadata_path = os.path.join(persist_directory, "metadata.pkl")
        
        # Load or create index
        self.index = None
        self.metadata = []
        self._load_or_create_index()
    
    def _load_or_create_index(self):
        """Load existing index or create new one"""
        if os.path.exists(self.index_path) and os.path.exists(self.metadata_path):
            self.index = faiss.read_index(self.index_path)
            with open(self.metadata_path, 'rb') as f:
                self.metadata = pickle.load(f)
            print(f"Loaded FAISS index with {self.index.ntotal} vectors")
        else:
            # Create new index (Inner Product for cosine similarity with normalized vectors)
            self.index = faiss.IndexFlatIP(self.dimension)
            self.metadata = []
            print("Created new FAISS index")
    
    def _save_index(self):
        """Save index and metadata to disk"""
        faiss.write_index(self.index, self.index_path)
        with open(self.metadata_path, 'wb') as f:
            pickle.dump(self.metadata, f)
    
    def add_assessments(self, assessments: List[Dict[str, Any]]) -> int:
        """
        Add assessments to the vector database.
        
        Args:
            assessments: List of assessment dictionaries
            
        Returns:
            Number of assessments added
        """
        if not assessments:
            return 0
        
        embeddings = []
        
        for assessment in assessments:
            # Create document text for embedding
            doc_text = f"{assessment.get('name', '')} {assessment.get('description', '')}"
            
            # Generate embedding
            embedding = self.embedding_service.embed_text(doc_text)
            embeddings.append(embedding)
            
            # Store metadata
            self.metadata.append({
                "name": assessment.get("name", ""),
                "url": assessment.get("url", ""),
                "test_type": assessment.get("test_type", []),
                "duration": assessment.get("duration") or "Not specified",
                "remote_testing": assessment.get("remote_testing", False),
                "adaptive_testing": assessment.get("adaptive_testing", False),
                "job_levels": assessment.get("job_levels", []),
                "description": assessment.get("description", "")[:500]
            })
        
        # Convert to numpy and normalize for cosine similarity
        embeddings_np = np.array(embeddings, dtype=np.float32)
        faiss.normalize_L2(embeddings_np)
        
        # Add to index
        self.index.add(embeddings_np)
        
        # Save to disk
        self._save_index()
        
        return len(assessments)
    
    def search(self, query: str, n_results: int = 10) -> List[Dict[str, Any]]:
        """
        Search for similar assessments based on query.
        
        Args:
            query: Search query text
            n_results: Number of results to return
            
        Returns:
            List of matching assessments with metadata
        """
        if self.index.ntotal == 0:
            return []
        
        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query)
        query_np = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(query_np)
        
        # Search
        scores, indices = self.index.search(query_np, min(n_results, self.index.ntotal))
        
        # Format results
        assessments = []
        for i, idx in enumerate(indices[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            
            meta = self.metadata[idx]
            assessment = {
                "name": meta.get("name", ""),
                "url": meta.get("url", ""),
                "test_type": meta.get("test_type", []),
                "duration": meta.get("duration"),
                "remote_testing": meta.get("remote_testing", False),
                "adaptive_testing": meta.get("adaptive_testing", False),
                "description": meta.get("description", ""),
                "score": float(scores[0][i])
            }
            assessments.append(assessment)
        
        return assessments
    
    def get_count(self) -> int:
        """Get the number of assessments in the database"""
        return self.index.ntotal if self.index else 0
    
    def clear(self):
        """Clear all assessments from the database"""
        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata = []
        self._save_index()


# Singleton instance
_vector_db = None


def get_vector_db() -> VectorDBService:
    """Get or create the vector database service singleton"""
    global _vector_db
    if _vector_db is None:
        _vector_db = VectorDBService()
    return _vector_db
