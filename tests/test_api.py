import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
import json

from main import app
from models.context import WorkflowType
from models.documents import DocumentType


class TestHealthEndpoint:
    """Test the health check endpoint"""
    
    def test_health_check_success(self, test_client):
        """Test successful health check"""
        with patch('main.qdrant_service') as mock_qdrant:
            mock_qdrant.health_check = AsyncMock(return_value=True)
            
            response = test_client.get("/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert "services" in data
    
    def test_health_check_failure(self, test_client):
        """Test health check failure"""
        with patch('main.qdrant_service') as mock_qdrant:
            mock_qdrant.health_check = AsyncMock(side_effect=Exception("Connection failed"))
            
            response = test_client.get("/health")
            
            assert response.status_code == 503
            assert "Service unhealthy" in response.json()["detail"]


class TestRootEndpoint:
    """Test the root endpoint"""
    
    def test_root_endpoint(self, test_client):
        """Test root endpoint returns API information"""
        response = test_client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "WMS Context API"
        assert data["version"] == "1.0.0"
        assert "docs_url" in data
        assert "health_url" in data


class TestContextQueryEndpoint:
    """Test the context query endpoint"""
    
    def test_context_query_success(self, test_client, mock_search_results):
        """Test successful context query"""
        with patch('main.document_service') as mock_doc_service, \
             patch('main.workflow_service') as mock_workflow_service, \
             patch('main.context_service') as mock_context_service:
            
            # Setup mocks
            mock_doc_service.search_documents = AsyncMock(return_value=mock_search_results)
            mock_workflow_service.get_session = AsyncMock(return_value=None)
            mock_context_service.synthesize_response = AsyncMock(return_value={
                "guidance": "Select the appropriate owner from the dropdown menu.",
                "confidence": 0.85,
                "next_steps": ["Click Owner dropdown", "Select ACME_001"],
                "references": ["Owner Selection Guide"],
                "workflow_hints": None,
                "error_recovery": None,
                "metadata": {"query_workflow_type": "inbound_order"}
            })
            
            request_data = {
                "workflow_type": "inbound_order",
                "current_step": "select_owner",
                "question": "How do I select the correct owner?",
                "session_id": "test-session-123"
            }
            
            response = test_client.post("/context/query", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "guidance" in data
            assert "confidence" in data
            assert "next_steps" in data
            assert "references" in data
    
    def test_context_query_validation_error(self, test_client):
        """Test context query with invalid workflow type"""
        request_data = {
            "workflow_type": "invalid_workflow",
            "question": "How do I do something?"
        }
        
        response = test_client.post("/context/query", json=request_data)
        
        assert response.status_code == 422  # Validation error
        assert "detail" in response.json()
    
    def test_context_query_missing_question(self, test_client):
        """Test context query without question"""
        request_data = {
            "workflow_type": "inbound_order"
            # Missing required 'question' field
        }
        
        response = test_client.post("/context/query", json=request_data)
        
        assert response.status_code == 422
        detail = response.json()["detail"]
        assert any("question" in error["loc"] for error in detail)
    
    def test_context_query_service_error(self, test_client):
        """Test context query when service fails"""
        with patch('main.document_service') as mock_doc_service:
            mock_doc_service.search_documents = AsyncMock(side_effect=Exception("Search failed"))
            
            request_data = {
                "workflow_type": "inbound_order",
                "question": "How do I select owner?"
            }
            
            response = test_client.post("/context/query", json=request_data)
            
            assert response.status_code == 500
            assert "Failed to process query" in response.json()["detail"]


class TestWorkflowEndpoints:
    """Test workflow management endpoints"""
    
    def test_start_workflow_success(self, test_client, sample_workflow_session):
        """Test successful workflow start"""
        with patch('main.workflow_service') as mock_workflow_service:
            mock_workflow_service.create_session = AsyncMock(return_value=sample_workflow_session)
            
            response = test_client.post("/workflow/inbound_order/start")
            
            assert response.status_code == 200
            data = response.json()
            assert data["session_id"] == sample_workflow_session.session_id
            assert data["workflow_type"] == sample_workflow_session.workflow_type.value
            assert data["current_step"] == sample_workflow_session.current_step
            assert data["status"] == "started"
    
    def test_start_workflow_invalid_type(self, test_client):
        """Test starting workflow with invalid type"""
        with patch('main.workflow_service') as mock_workflow_service:
            mock_workflow_service.create_session = AsyncMock(
                side_effect=ValueError("Invalid workflow type")
            )
            
            response = test_client.post("/workflow/invalid_workflow/start")
            
            assert response.status_code == 500
            assert "Failed to start workflow" in response.json()["detail"]
    
    def test_complete_workflow_step_success(self, test_client, sample_workflow_session):
        """Test successful step completion"""
        with patch('main.workflow_service') as mock_workflow_service:
            # Update session for completed step
            updated_session = sample_workflow_session.copy()
            updated_session.current_step = "select_project"
            updated_session.steps_completed = ["select_owner"]
            
            mock_workflow_service.complete_step = AsyncMock(return_value=updated_session)
            
            request_data = {
                "session_id": "test-session-123",
                "step_data": {"selected_owner": "ACME_001"}
            }
            
            response = test_client.post(
                "/workflow/inbound_order/step/select_owner/complete",
                json=request_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["session_id"] == "test-session-123"
            assert data["completed_step"] == "select_owner"
            assert data["current_step"] == "select_project"
            assert data["status"] == "step_completed"
    
    def test_complete_workflow_step_not_found(self, test_client):
        """Test step completion with non-existent session"""
        with patch('main.workflow_service') as mock_workflow_service:
            mock_workflow_service.complete_step = AsyncMock(
                side_effect=ValueError("Session not found")
            )
            
            request_data = {
                "session_id": "non-existent-session",
                "step_data": {}
            }
            
            response = test_client.post(
                "/workflow/inbound_order/step/select_owner/complete",
                json=request_data
            )
            
            assert response.status_code == 404
            assert "Session not found" in response.json()["detail"]


class TestDocumentEndpoints:
    """Test document management endpoints"""
    
    def test_add_document_success(self, test_client, sample_document):
        """Test successful document addition"""
        with patch('main.document_service') as mock_doc_service:
            mock_doc_service.add_document = AsyncMock(return_value=True)
            
            document_data = sample_document.dict()
            response = test_client.post("/documents", json=document_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["document_id"] == sample_document.id
            assert data["status"] == "added"
            assert "successfully added" in data["message"]
    
    def test_add_document_validation_error(self, test_client):
        """Test document addition with invalid data"""
        invalid_document = {
            "id": "test-doc",
            "title": "",  # Empty title should fail validation
            "content": "Some content",
            "document_type": "guide",
            "workflow_types": []  # Empty workflow types should fail
        }
        
        response = test_client.post("/documents", json=invalid_document)
        
        assert response.status_code == 422
    
    def test_add_document_service_error(self, test_client, sample_document):
        """Test document addition when service fails"""
        with patch('main.document_service') as mock_doc_service:
            mock_doc_service.add_document = AsyncMock(side_effect=Exception("Storage failed"))
            
            document_data = sample_document.dict()
            response = test_client.post("/documents", json=document_data)
            
            assert response.status_code == 500
            assert "Failed to add document" in response.json()["detail"]
    
    def test_search_documents_success(self, test_client, mock_search_results):
        """Test successful document search"""
        with patch('main.document_service') as mock_doc_service:
            mock_doc_service.search_documents = AsyncMock(return_value=mock_search_results)
            
            response = test_client.get("/documents/search?query=owner+selection&limit=5")
            
            assert response.status_code == 200
            data = response.json()
            assert data["query"] == "owner selection"
            assert "results" in data
            assert len(data["results"]) == len(mock_search_results)
    
    def test_search_documents_with_filters(self, test_client, mock_search_results):
        """Test document search with workflow type filter"""
        with patch('main.document_service') as mock_doc_service:
            mock_doc_service.search_documents = AsyncMock(return_value=mock_search_results)
            
            response = test_client.get(
                "/documents/search?query=owner&workflow_type=inbound_order&limit=3"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["query"] == "owner"
    
    def test_search_documents_empty_query(self, test_client):
        """Test document search with empty query"""
        response = test_client.get("/documents/search")
        
        assert response.status_code == 422  # Missing required query parameter
    
    def test_search_documents_service_error(self, test_client):
        """Test document search when service fails"""
        with patch('main.document_service') as mock_doc_service:
            mock_doc_service.search_documents = AsyncMock(side_effect=Exception("Search failed"))
            
            response = test_client.get("/documents/search?query=test")
            
            assert response.status_code == 500
            assert "Failed to search documents" in response.json()["detail"]


class TestAPIDocumentation:
    """Test API documentation endpoints"""
    
    def test_openapi_schema_accessible(self, test_client):
        """Test that OpenAPI schema is accessible"""
        response = test_client.get("/openapi.json")
        
        assert response.status_code == 200
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert schema["info"]["title"] == "WMS Context API"
    
    def test_docs_ui_accessible(self, test_client):
        """Test that Swagger UI is accessible"""
        response = test_client.get("/docs")
        
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
    
    def test_redoc_accessible(self, test_client):
        """Test that ReDoc is accessible"""
        response = test_client.get("/redoc")
        
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]


class TestErrorHandling:
    """Test error handling across the API"""
    
    def test_404_on_invalid_endpoint(self, test_client):
        """Test 404 response for invalid endpoints"""
        response = test_client.get("/invalid/endpoint")
        
        assert response.status_code == 404
    
    def test_405_on_wrong_method(self, test_client):
        """Test 405 response for wrong HTTP method"""
        response = test_client.get("/context/query")  # Should be POST
        
        assert response.status_code == 405
    
    def test_422_on_invalid_json(self, test_client):
        """Test 422 response for invalid JSON in request body"""
        response = test_client.post(
            "/context/query",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422


# Integration tests (require actual services)
@pytest.mark.integration
class TestAPIIntegration:
    """Integration tests that require actual services"""
    
    @pytest.mark.asyncio
    async def test_full_workflow_integration(self, test_client):
        """Test full workflow from start to query"""
        # This would test the full integration with real services
        # Skip for now since it requires actual Qdrant and embedding services
        pytest.skip("Integration test requires actual services")
    
    @pytest.mark.asyncio
    async def test_document_to_search_integration(self, test_client):
        """Test adding document and then searching for it"""
        # This would test the full document lifecycle
        pytest.skip("Integration test requires actual services")