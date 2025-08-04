import logging
from typing import List, Union
from sentence_transformers import SentenceTransformer
import numpy as np
import torch

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating text embeddings using sentence-transformers"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the embedding service
        
        Args:
            model_name: Name of the sentence-transformers model to use
        """
        self.model_name = model_name
        self.model = None
        self.vector_size = None
        self._load_model()
        
    def _load_model(self):
        """Load the sentence-transformers model"""
        try:
            logger.info(f"Loading sentence-transformers model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            
            # Get vector size by encoding a test string
            test_embedding = self.model.encode(["test"])
            self.vector_size = test_embedding.shape[1]
            
            logger.info(f"Model loaded successfully. Vector size: {self.vector_size}")
            
        except Exception as e:
            logger.error(f"Failed to load model '{self.model_name}': {e}")
            raise
    
    def encode_text(self, text: str) -> List[float]:
        """
        Encode a single text string into a vector embedding
        
        Args:
            text: Text to encode
            
        Returns:
            List of floats representing the embedding vector
        """
        try:
            if not text or not text.strip():
                logger.warning("Empty text provided for encoding")
                return [0.0] * self.vector_size
            
            # Clean and preprocess text
            cleaned_text = self._preprocess_text(text)
            
            # Generate embedding
            embedding = self.model.encode([cleaned_text])
            
            # Convert to list and return
            return embedding[0].tolist()
            
        except Exception as e:
            logger.error(f"Failed to encode text: {e}")
            # Return zero vector as fallback
            return [0.0] * self.vector_size
    
    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Encode multiple texts into vector embeddings
        
        Args:
            texts: List of texts to encode
            
        Returns:
            List of embedding vectors
        """
        try:
            if not texts:
                logger.warning("Empty text list provided for batch encoding")
                return []
            
            # Clean and preprocess texts
            cleaned_texts = [self._preprocess_text(text) for text in texts]
            
            # Generate embeddings
            embeddings = self.model.encode(cleaned_texts)
            
            # Convert to list of lists
            return embeddings.tolist()
            
        except Exception as e:
            logger.error(f"Failed to encode text batch: {e}")
            # Return zero vectors as fallback
            return [[0.0] * self.vector_size] * len(texts)
    
    def _preprocess_text(self, text: str) -> str:
        """
        Preprocess text before encoding
        
        Args:
            text: Raw text to preprocess
            
        Returns:
            Cleaned and preprocessed text
        """
        if not text:
            return ""
        
        # Basic text cleaning
        cleaned = text.strip()
        
        # Remove excessive whitespace
        cleaned = ' '.join(cleaned.split())
        
        # Truncate if too long (model has max token limits)
        max_length = 512  # Conservative limit for most sentence transformers
        if len(cleaned.split()) > max_length:
            cleaned = ' '.join(cleaned.split()[:max_length])
            logger.warning(f"Text truncated to {max_length} words")
        
        return cleaned
    
    def compute_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Compute cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score between -1 and 1
        """
        try:
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Compute cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Failed to compute similarity: {e}")
            return 0.0
    
    def compute_similarities(
        self, 
        query_embedding: List[float], 
        document_embeddings: List[List[float]]
    ) -> List[float]:
        """
        Compute similarities between a query embedding and multiple document embeddings
        
        Args:
            query_embedding: Query vector
            document_embeddings: List of document vectors
            
        Returns:
            List of similarity scores
        """
        try:
            similarities = []
            for doc_embedding in document_embeddings:
                similarity = self.compute_similarity(query_embedding, doc_embedding)
                similarities.append(similarity)
            
            return similarities
            
        except Exception as e:
            logger.error(f"Failed to compute similarities: {e}")
            return [0.0] * len(document_embeddings)
    
    def get_model_info(self) -> dict:
        """
        Get information about the loaded model
        
        Returns:
            Dictionary with model information
        """
        return {
            "model_name": self.model_name,
            "vector_size": self.vector_size,
            "max_seq_length": getattr(self.model, 'max_seq_length', 'unknown'),
            "device": str(self.model.device) if self.model else 'unknown'
        }
    
    def encode_for_search(self, text: str) -> List[float]:
        """
        Encode text specifically optimized for search queries
        
        Args:
            text: Search query text
            
        Returns:
            Embedding vector optimized for search
        """
        # For now, use the same encoding as regular text
        # Could be extended with query-specific preprocessing
        return self.encode_text(text)
    
    def encode_for_storage(self, text: str) -> List[float]:
        """
        Encode text specifically optimized for document storage
        
        Args:
            text: Document text to store
            
        Returns:
            Embedding vector optimized for storage
        """
        # For now, use the same encoding as regular text
        # Could be extended with document-specific preprocessing
        return self.encode_text(text)