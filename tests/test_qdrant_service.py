import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from qdrant_client.models import ScoredPoint

from services.qdrant_service import QdrantService


class TestQdrantService:
    """Test the Qdrant service"""
    
    @pytest.fixture
    def qdrant_service(self):
        """Create a QdrantService instance for testing"""
        with patch('services.qdrant_service.QdrantClient'), \
             patch('services.qdrant_service.AsyncQdrantClient'):
            service = QdrantService("http://localhost:6333")
            return service
    
    @pytest.mark.asyncio
    async def test_health_check_success(self, qdrant_service):
        """Test successful health check"""
        # Mock the async client
        qdrant_service.async_client.get_collections = AsyncMock(return_value=MagicMock())
        
        result = await qdrant_service.health_check()
        
        assert result is True
        qdrant_service.async_client.get_collections.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_health_check_failure(self, qdrant_service):
        """Test health check failure"""
        qdrant_service.async_client.get_collections = AsyncMock(
            side_effect=Exception("Connection failed")
        )
        
        result = await qdrant_service.health_check()
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_setup_collection_new(self, qdrant_service):
        """Test setting up a new collection"""
        # Mock collections response (empty)
        mock_collections = MagicMock()
        mock_collections.collections = []
        qdrant_service.async_client.get_collections = AsyncMock(return_value=mock_collections)
        qdrant_service.async_client.create_collection = AsyncMock()
        
        result = await qdrant_service.setup_collection()
        
        assert result is True
        qdrant_service.async_client.create_collection.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_setup_collection_existing(self, qdrant_service):
        """Test setting up collection when it already exists"""
        # Mock collections response (collection exists)
        mock_collection = MagicMock()
        mock_collection.name = qdrant_service.collection_name
        mock_collections = MagicMock()
        mock_collections.collections = [mock_collection]
        
        qdrant_service.async_client.get_collections = AsyncMock(return_value=mock_collections)
        qdrant_service.async_client.create_collection = AsyncMock()
        
        result = await qdrant_service.setup_collection()
        
        assert result is True
        qdrant_service.async_client.create_collection.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_add_document_success(self, qdrant_service):
        """Test successful document addition"""
        qdrant_service.async_client.upsert = AsyncMock()
        
        document_id = "test-doc-1"
        embedding = [0.1] * 384
        payload = {"title": "Test Document", "content": "Test content"}
        
        result = await qdrant_service.add_document(document_id, embedding, payload)
        
        assert result is True
        qdrant_service.async_client.upsert.assert_called_once()
        
        # Check the call arguments
        call_args = qdrant_service.async_client.upsert.call_args
        assert call_args[1]["collection_name"] == qdrant_service.collection_name
        assert len(call_args[1]["points"]) == 1
        
        point = call_args[1]["points"][0]
        assert point.id == document_id
        assert point.vector == embedding
        assert point.payload == payload
    
    @pytest.mark.asyncio
    async def test_add_document_failure(self, qdrant_service):
        """Test document addition failure"""
        qdrant_service.async_client.upsert = AsyncMock(side_effect=Exception("Storage failed"))
        
        result = await qdrant_service.add_document("test-doc", [0.1] * 384, {})
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_search_documents_success(self, qdrant_service):
        """Test successful document search"""
        # Create mock search results
        mock_result = MagicMock(spec=ScoredPoint)
        mock_result.id = "test-doc-1"
        mock_result.score = 0.85
        mock_result.payload = {"title": "Test Document"}
        
        qdrant_service.async_client.search = AsyncMock(return_value=[mock_result])
        
        query_embedding = [0.1] * 384
        results = await qdrant_service.search_documents(
            query_embedding=query_embedding,
            limit=5,
            workflow_type="inbound_order"
        )
        
        assert len(results) == 1
        assert results[0].id == "test-doc-1"
        assert results[0].score == 0.85
        
        # Verify search was called with correct parameters
        qdrant_service.async_client.search.assert_called_once()
        call_args = qdrant_service.async_client.search.call_args
        assert call_args[1]["collection_name"] == qdrant_service.collection_name
        assert call_args[1]["query_vector"] == query_embedding
        assert call_args[1]["limit"] == 5
    
    @pytest.mark.asyncio
    async def test_search_documents_with_filters(self, qdrant_service):
        """Test document search with filters"""
        qdrant_service.async_client.search = AsyncMock(return_value=[])
        
        await qdrant_service.search_documents(
            query_embedding=[0.1] * 384,
            limit=5,
            workflow_type="inbound_order",
            document_type="guide",
            score_threshold=0.7
        )
        
        # Verify search was called with filters
        call_args = qdrant_service.async_client.search.call_args
        assert call_args[1]["query_filter"] is not None
        assert call_args[1]["score_threshold"] == 0.7
    
    @pytest.mark.asyncio
    async def test_search_documents_failure(self, qdrant_service):
        """Test document search failure"""
        qdrant_service.async_client.search = AsyncMock(side_effect=Exception("Search failed"))
        
        results = await qdrant_service.search_documents([0.1] * 384)
        
        assert results == []
    
    @pytest.mark.asyncio
    async def test_get_document_success(self, qdrant_service):
        """Test successful document retrieval"""
        mock_point = MagicMock()
        mock_point.id = "test-doc-1"
        mock_point.payload = {"title": "Test Document"}
        
        qdrant_service.async_client.retrieve = AsyncMock(return_value=[mock_point])
        
        result = await qdrant_service.get_document("test-doc-1")
        
        assert result == mock_point
        qdrant_service.async_client.retrieve.assert_called_once_with(
            collection_name=qdrant_service.collection_name,
            ids=["test-doc-1"],
            with_payload=True,
            with_vectors=False
        )
    
    @pytest.mark.asyncio
    async def test_get_document_not_found(self, qdrant_service):
        """Test document retrieval when document not found"""
        qdrant_service.async_client.retrieve = AsyncMock(return_value=[])
        
        result = await qdrant_service.get_document("non-existent-doc")
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_document_failure(self, qdrant_service):
        """Test document retrieval failure"""
        qdrant_service.async_client.retrieve = AsyncMock(side_effect=Exception("Retrieval failed"))
        
        result = await qdrant_service.get_document("test-doc-1")
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_delete_document_success(self, qdrant_service):
        """Test successful document deletion"""
        qdrant_service.async_client.delete = AsyncMock()
        
        result = await qdrant_service.delete_document("test-doc-1")
        
        assert result is True
        qdrant_service.async_client.delete.assert_called_once_with(
            collection_name=qdrant_service.collection_name,
            points_selector=["test-doc-1"]
        )
    
    @pytest.mark.asyncio
    async def test_delete_document_failure(self, qdrant_service):
        """Test document deletion failure"""
        qdrant_service.async_client.delete = AsyncMock(side_effect=Exception("Deletion failed"))
        
        result = await qdrant_service.delete_document("test-doc-1")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_get_collection_info_success(self, qdrant_service):
        """Test successful collection info retrieval"""
        mock_info = MagicMock()
        mock_info.name = qdrant_service.collection_name
        mock_info.status = "green"
        mock_info.points_count = 100
        mock_info.vectors_count = 100
        mock_info.config.params.vectors.size = 384
        mock_info.config.params.vectors.distance = "Cosine"
        
        qdrant_service.async_client.get_collection = AsyncMock(return_value=mock_info)
        
        result = await qdrant_service.get_collection_info()
        
        assert result is not None
        assert result["name"] == qdrant_service.collection_name
        assert result["status"] == "green"
        assert result["points_count"] == 100
        assert result["vector_size"] == 384
    
    @pytest.mark.asyncio
    async def test_get_collection_info_failure(self, qdrant_service):
        """Test collection info retrieval failure"""
        qdrant_service.async_client.get_collection = AsyncMock(
            side_effect=Exception("Info retrieval failed")
        )
        
        result = await qdrant_service.get_collection_info()
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_update_document_payload_success(self, qdrant_service):
        """Test successful document payload update"""
        qdrant_service.async_client.set_payload = AsyncMock()
        
        document_id = "test-doc-1"
        payload = {"title": "Updated Title", "content": "Updated content"}
        
        result = await qdrant_service.update_document_payload(document_id, payload)
        
        assert result is True
        qdrant_service.async_client.set_payload.assert_called_once_with(
            collection_name=qdrant_service.collection_name,
            payload=payload,
            points=[document_id]
        )
    
    @pytest.mark.asyncio
    async def test_update_document_payload_failure(self, qdrant_service):
        """Test document payload update failure"""
        qdrant_service.async_client.set_payload = AsyncMock(
            side_effect=Exception("Update failed")
        )
        
        result = await qdrant_service.update_document_payload("test-doc-1", {})
        
        assert result is False


@pytest.mark.integration
class TestQdrantServiceIntegration:
    """Integration tests for Qdrant service (require actual Qdrant instance)"""
    
    @pytest.mark.asyncio
    async def test_full_document_lifecycle(self):
        """Test complete document lifecycle with real Qdrant"""
        # This would test with a real Qdrant instance
        pytest.skip("Integration test requires actual Qdrant instance")
    
    @pytest.mark.asyncio
    async def test_search_accuracy(self):
        """Test search accuracy with real embeddings"""
        pytest.skip("Integration test requires actual Qdrant instance")