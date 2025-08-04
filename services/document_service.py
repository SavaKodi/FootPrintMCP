import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from models.documents import Document, SearchResult
from services.qdrant_service import QdrantService
from services.embedding_service import EmbeddingService
from qdrant_client.models import ScoredPoint

logger = logging.getLogger(__name__)


class DocumentService:
    """Service for document management with semantic search capabilities"""
    
    def __init__(self, qdrant_service: QdrantService, embedding_service: EmbeddingService):
        """
        Initialize document service
        
        Args:
            qdrant_service: Qdrant vector database service
            embedding_service: Text embedding service
        """
        self.qdrant = qdrant_service
        self.embeddings = embedding_service
        
        logger.info("Document service initialized")
    
    async def add_document(self, document: Document) -> bool:
        """
        Add a document to the knowledge base with vector embedding
        
        Args:
            document: Document object to add
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            logger.info(f"Adding document: {document.id}")
            
            # Prepare text for embedding (combine title and content)
            text_for_embedding = self._prepare_text_for_embedding(document)
            
            # Generate embedding
            embedding = self.embeddings.encode_text(text_for_embedding)
            
            # Prepare payload for Qdrant
            payload = self._prepare_document_payload(document)
            
            # Store in Qdrant
            success = await self.qdrant.add_document(
                document_id=document.id,
                embedding=embedding,
                payload=payload
            )
            
            if success:
                logger.info(f"Successfully added document: {document.id}")
            else:
                logger.error(f"Failed to add document: {document.id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error adding document {document.id}: {e}")
            return False
    
    async def search_documents(
        self,
        query: str,
        limit: int = 5,
        workflow_type: Optional[str] = None,
        document_type: Optional[str] = None,
        min_score: float = 0.3
    ) -> List[ScoredPoint]:
        """
        Search for documents using semantic similarity
        
        Args:
            query: Search query text
            limit: Maximum number of results
            workflow_type: Filter by workflow type
            document_type: Filter by document type
            min_score: Minimum similarity score threshold
            
        Returns:
            List of search results with similarity scores
        """
        try:
            logger.info(f"Searching documents for query: '{query}' (limit: {limit})")
            
            # Generate query embedding
            query_embedding = self.embeddings.encode_for_search(query)
            
            # Search in Qdrant
            search_results = await self.qdrant.search_documents(
                query_embedding=query_embedding,
                limit=limit,
                workflow_type=workflow_type,
                document_type=document_type,
                score_threshold=min_score
            )
            
            logger.info(f"Found {len(search_results)} documents matching query")
            return search_results
            
        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            return []
    
    async def get_document(self, document_id: str) -> Optional[Document]:
        """
        Retrieve a specific document by ID
        
        Args:
            document_id: ID of the document to retrieve
            
        Returns:
            Document object if found, None otherwise
        """
        try:
            point = await self.qdrant.get_document(document_id)
            
            if point and point.payload:
                return self._payload_to_document(point.payload)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving document {document_id}: {e}")
            return None
    
    async def update_document(self, document: Document) -> bool:
        """
        Update an existing document
        
        Args:
            document: Updated document object
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Check if document exists
            existing = await self.get_document(document.id)
            if not existing:
                logger.warning(f"Document {document.id} not found for update")
                return False
            
            # Update timestamp
            document.updated_at = datetime.utcnow()
            
            # Add/update the document (this will overwrite existing)
            return await self.add_document(document)
            
        except Exception as e:
            logger.error(f"Error updating document {document.id}: {e}")
            return False
    
    async def delete_document(self, document_id: str) -> bool:
        """
        Delete a document from the knowledge base
        
        Args:
            document_id: ID of the document to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            return await self.qdrant.delete_document(document_id)
            
        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {e}")
            return False
    
    async def get_similar_documents(
        self,
        document_id: str,
        limit: int = 5,
        min_score: float = 0.5
    ) -> List[ScoredPoint]:
        """
        Find documents similar to a given document
        
        Args:
            document_id: ID of the reference document
            limit: Maximum number of similar documents to return
            min_score: Minimum similarity score threshold
            
        Returns:
            List of similar documents
        """
        try:
            # Get the reference document
            reference_doc = await self.get_document(document_id)
            if not reference_doc:
                logger.warning(f"Reference document {document_id} not found")
                return []
            
            # Prepare text and search
            text_for_search = self._prepare_text_for_embedding(reference_doc)
            
            return await self.search_documents(
                query=text_for_search,
                limit=limit + 1,  # +1 to account for the reference document itself
                min_score=min_score
            )
            
        except Exception as e:
            logger.error(f"Error finding similar documents to {document_id}: {e}")
            return []
    
    def _prepare_text_for_embedding(self, document: Document) -> str:
        """
        Prepare document text for embedding generation
        
        Args:
            document: Document to process
            
        Returns:
            Combined text optimized for embedding
        """
        # Combine title and content with appropriate weighting
        # Title is more important, so we repeat it or give it prominence
        text_parts = []
        
        # Add title (with extra weight)
        text_parts.append(document.title)
        text_parts.append(document.title)  # Repeat for emphasis
        
        # Add content
        text_parts.append(document.content)
        
        # Add keywords if available
        if document.keywords:
            text_parts.append(" ".join(document.keywords))
        
        # Add workflow types for context
        workflow_text = " ".join([wf.value for wf in document.workflow_types])
        text_parts.append(workflow_text)
        
        return " ".join(text_parts)
    
    def _prepare_document_payload(self, document: Document) -> Dict[str, Any]:
        """
        Prepare document data for Qdrant payload
        
        Args:
            document: Document to process
            
        Returns:
            Dictionary suitable for Qdrant payload
        """
        payload = {
            "id": document.id,
            "title": document.title,
            "content": document.content,
            "document_type": document.document_type.value,
            "workflow_types": [wt.value for wt in document.workflow_types],
            "keywords": document.keywords,
            "version": document.version,
            "is_active": document.is_active,
            "created_at": document.created_at.isoformat() if document.created_at else None,
            "updated_at": document.updated_at.isoformat() if document.updated_at else None,
            "author": document.author
        }
        
        # Add metadata if present
        if document.metadata:
            payload["metadata"] = document.metadata
        
        return payload
    
    def _payload_to_document(self, payload: Dict[str, Any]) -> Document:
        """
        Convert Qdrant payload back to Document object
        
        Args:
            payload: Qdrant payload dictionary
            
        Returns:
            Document object
        """
        # Parse timestamps
        created_at = None
        updated_at = None
        
        if payload.get("created_at"):
            created_at = datetime.fromisoformat(payload["created_at"])
        if payload.get("updated_at"):
            updated_at = datetime.fromisoformat(payload["updated_at"])
        
        return Document(
            id=payload["id"],
            title=payload["title"],
            content=payload["content"],
            document_type=payload["document_type"],
            workflow_types=payload["workflow_types"],
            keywords=payload.get("keywords", []),
            metadata=payload.get("metadata"),
            version=payload.get("version", "1.0"),
            created_at=created_at,
            updated_at=updated_at,
            author=payload.get("author"),
            is_active=payload.get("is_active", True)
        )
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the document collection
        
        Returns:
            Dictionary with collection statistics
        """
        try:
            stats = await self.qdrant.get_collection_info()
            if stats:
                return {
                    "total_documents": stats.get("points_count", 0),
                    "vector_size": stats.get("vector_size", 0),
                    "collection_status": stats.get("status", "unknown"),
                    "embedding_model": self.embeddings.model_name
                }
            return {}
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {}