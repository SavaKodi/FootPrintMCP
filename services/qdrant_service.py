import logging
from typing import List, Optional, Dict, Any
from qdrant_client import QdrantClient, AsyncQdrantClient  
from qdrant_client.models import (
    VectorParams, 
    Distance, 
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    ScoredPoint
)
from qdrant_client.http.exceptions import ResponseHandlingException

logger = logging.getLogger(__name__)


class QdrantService:
    """Service for managing Qdrant vector database operations"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        """
        Initialize Qdrant service
        
        Args:
            qdrant_url: URL of the Qdrant instance
        """
        self.qdrant_url = qdrant_url
        self.client = QdrantClient(url=qdrant_url)
        self.async_client = AsyncQdrantClient(url=qdrant_url)
        self.collection_name = "wms_documents"
        self.vector_size = 384  # all-MiniLM-L6-v2 embedding size
        
        logger.info(f"Initialized Qdrant service with URL: {qdrant_url}")
    
    async def health_check(self) -> bool:
        """
        Check if Qdrant is healthy and accessible
        
        Returns:
            bool: True if healthy, False otherwise
        """
        try:
            collections = await self.async_client.get_collections()
            logger.info("Qdrant health check passed")
            return True
        except Exception as e:
            logger.error(f"Qdrant health check failed: {e}")
            return False
    
    async def setup_collection(self) -> bool:
        """
        Setup the documents collection in Qdrant
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Check if collection already exists
            collections = await self.async_client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name in collection_names:
                logger.info(f"Collection '{self.collection_name}' already exists")
                return True
            
            # Create collection
            await self.async_client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=Distance.COSINE
                )
            )
            
            logger.info(f"Created collection '{self.collection_name}' with vector size {self.vector_size}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup collection: {e}")
            return False
    
    async def add_document(
        self, 
        document_id: str, 
        embedding: List[float], 
        payload: Dict[str, Any]
    ) -> bool:
        """
        Add a document with its embedding to Qdrant
        
        Args:
            document_id: Unique identifier for the document
            embedding: Vector embedding of the document
            payload: Metadata and content of the document
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            point = PointStruct(
                id=document_id,
                vector=embedding,
                payload=payload
            )
            
            await self.async_client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            logger.info(f"Added document '{document_id}' to Qdrant")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add document '{document_id}': {e}")
            return False
    
    async def search_documents(
        self,
        query_embedding: List[float],
        limit: int = 5,
        workflow_type: Optional[str] = None,
        document_type: Optional[str] = None,
        score_threshold: float = 0.0
    ) -> List[ScoredPoint]:
        """
        Search for similar documents using vector similarity
        
        Args:
            query_embedding: Vector embedding of the search query
            limit: Maximum number of results to return
            workflow_type: Filter by workflow type
            document_type: Filter by document type  
            score_threshold: Minimum similarity score threshold
            
        Returns:
            List of ScoredPoint objects with similarity scores
        """
        try:
            # Build filter conditions
            filter_conditions = []
            
            if workflow_type:
                filter_conditions.append(
                    FieldCondition(
                        key="workflow_types",
                        match=MatchValue(value=workflow_type)
                    )
                )
            
            if document_type:
                filter_conditions.append(
                    FieldCondition(
                        key="document_type", 
                        match=MatchValue(value=document_type)
                    )
                )
            
            # Add active document filter
            filter_conditions.append(
                FieldCondition(
                    key="is_active",
                    match=MatchValue(value=True)
                )
            )
            
            # Create filter if conditions exist
            search_filter = None
            if filter_conditions:
                search_filter = Filter(must=filter_conditions)
            
            # Perform search
            search_results = await self.async_client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=search_filter,
                limit=limit,
                score_threshold=score_threshold
            )
            
            logger.info(f"Found {len(search_results)} documents for query (threshold: {score_threshold})")
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to search documents: {e}")
            return []
    
    async def get_document(self, document_id: str) -> Optional[ScoredPoint]:
        """
        Retrieve a specific document by ID
        
        Args:
            document_id: ID of the document to retrieve
            
        Returns:
            ScoredPoint object if found, None otherwise
        """
        try:
            points = await self.async_client.retrieve(
                collection_name=self.collection_name,
                ids=[document_id],
                with_payload=True,
                with_vectors=False
            )
            
            if points:
                logger.info(f"Retrieved document '{document_id}'")
                return points[0]
            else:
                logger.warning(f"Document '{document_id}' not found")
                return None
                
        except Exception as e:
            logger.error(f"Failed to retrieve document '{document_id}': {e}")
            return None
    
    async def delete_document(self, document_id: str) -> bool:
        """
        Delete a document from Qdrant
        
        Args:
            document_id: ID of the document to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            await self.async_client.delete(
                collection_name=self.collection_name,
                points_selector=[document_id]
            )
            
            logger.info(f"Deleted document '{document_id}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete document '{document_id}': {e}")
            return False
    
    async def get_collection_info(self) -> Optional[Dict[str, Any]]:
        """
        Get information about the documents collection
        
        Returns:
            Collection information dict or None if failed
        """
        try:
            info = await self.async_client.get_collection(self.collection_name)
            return {
                "name": info.name,
                "status": info.status,
                "points_count": info.points_count,
                "vectors_count": info.vectors_count,
                "vector_size": info.config.params.vectors.size,
                "distance": info.config.params.vectors.distance
            }
        except Exception as e:
            logger.error(f"Failed to get collection info: {e}")
            return None
    
    async def update_document_payload(
        self, 
        document_id: str, 
        payload: Dict[str, Any]
    ) -> bool:
        """
        Update the payload (metadata) of an existing document
        
        Args:
            document_id: ID of the document to update
            payload: New payload data
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            await self.async_client.set_payload(
                collection_name=self.collection_name,
                payload=payload,
                points=[document_id]
            )
            
            logger.info(f"Updated payload for document '{document_id}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update payload for document '{document_id}': {e}")
            return False