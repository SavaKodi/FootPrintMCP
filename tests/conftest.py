import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient
import tempfile
import os

from main import app
from services.qdrant_service import QdrantService
from services.embedding_service import EmbeddingService
from services.document_service import DocumentService
from services.workflow_service import WorkflowService
from services.context_service import ContextService
from models.documents import Document, DocumentType
from models.context import WorkflowType
from models.workflow import WorkflowSession, WorkflowStatus


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_qdrant_service():
    """Create a mock Qdrant service for testing"""
    mock_service = MagicMock(spec=QdrantService)
    mock_service.health_check = AsyncMock(return_value=True)
    mock_service.setup_collection = AsyncMock(return_value=True)
    mock_service.add_document = AsyncMock(return_value=True)
    mock_service.search_documents = AsyncMock(return_value=[])
    mock_service.get_document = AsyncMock(return_value=None)
    mock_service.delete_document = AsyncMock(return_value=True)
    mock_service.get_collection_info = AsyncMock(return_value={
        "points_count": 0,
        "vector_size": 384,
        "status": "green"
    })
    return mock_service


@pytest.fixture
def mock_embedding_service():
    """Create a mock embedding service for testing"""
    mock_service = MagicMock(spec=EmbeddingService)
    mock_service.model_name = "test-model"
    mock_service.vector_size = 384
    mock_service.encode_text = MagicMock(return_value=[0.1] * 384)
    mock_service.encode_batch = MagicMock(return_value=[[0.1] * 384, [0.2] * 384])
    mock_service.compute_similarity = MagicMock(return_value=0.8)
    mock_service.get_model_info = MagicMock(return_value={
        "model_name": "test-model",
        "vector_size": 384
    })
    return mock_service


@pytest.fixture
def mock_document_service():
    """Create a mock document service for testing"""
    mock_service = MagicMock(spec=DocumentService)
    mock_service.add_document = AsyncMock(return_value=True)
    mock_service.search_documents = AsyncMock(return_value=[])
    mock_service.get_document = AsyncMock(return_value=None)
    mock_service.update_document = AsyncMock(return_value=True)
    mock_service.delete_document = AsyncMock(return_value=True)
    return mock_service


@pytest.fixture
def workflow_service():
    """Create a real workflow service for testing"""
    return WorkflowService(session_timeout_minutes=5)  # Short timeout for tests


@pytest.fixture
def context_service():
    """Create a real context service for testing"""
    return ContextService()


@pytest.fixture
def sample_document():
    """Create a sample document for testing"""
    return Document(
        id="test-doc-1",
        title="Inbound Order Owner Selection Guide",
        content="When processing inbound orders, selecting the correct owner is crucial for proper inventory management. The owner represents the entity that owns the inventory being received. To select an owner: 1. Click the Owner dropdown 2. Review available owners 3. Select the appropriate owner based on your delivery documentation.",
        document_type=DocumentType.GUIDE,
        workflow_types=[WorkflowType.INBOUND_ORDER],
        keywords=["owner", "selection", "inbound", "inventory"],
        version="1.0",
        author="Test Author"
    )


@pytest.fixture
def sample_documents():
    """Create multiple sample documents for testing"""
    return [
        Document(
            id="test-doc-1",
            title="Inbound Order Owner Selection Guide",
            content="When processing inbound orders, selecting the correct owner is crucial...",
            document_type=DocumentType.GUIDE,
            workflow_types=[WorkflowType.INBOUND_ORDER],
            keywords=["owner", "selection", "inbound"],
            version="1.0"
        ),
        Document(
            id="test-doc-2", 
            title="Project Selection Best Practices",
            content="After selecting an owner, the next step is choosing the appropriate project...",
            document_type=DocumentType.PROCEDURE,
            workflow_types=[WorkflowType.INBOUND_ORDER],
            keywords=["project", "selection", "best practices"],
            version="1.0"
        ),
        Document(
            id="test-doc-3",
            title="Warehouse Management Troubleshooting",
            content="Common issues in warehouse management and how to resolve them...",
            document_type=DocumentType.TROUBLESHOOTING,
            workflow_types=[WorkflowType.INBOUND_ORDER, WorkflowType.OUTBOUND_ORDER],
            keywords=["troubleshooting", "warehouse", "management"],
            version="1.0"
        )
    ]


@pytest.fixture
def sample_workflow_session():
    """Create a sample workflow session for testing"""
    return WorkflowSession(
        session_id="test-session-123",
        workflow_type=WorkflowType.INBOUND_ORDER,
        current_step="select_owner",
        status=WorkflowStatus.IN_PROGRESS,
        steps_completed=[],
        step_data={}
    )


@pytest.fixture
def test_client():
    """Create a test client for the FastAPI app"""
    return TestClient(app)


@pytest.fixture
def mock_scored_point():
    """Create a mock scored point for Qdrant search results"""
    mock_point = MagicMock()
    mock_point.id = "test-doc-1"
    mock_point.score = 0.85
    mock_point.payload = {
        "id": "test-doc-1",
        "title": "Test Document",
        "content": "This is test content for the document.",
        "document_type": "guide",
        "workflow_types": ["inbound_order"],
        "keywords": ["test", "document"],
        "is_active": True,
        "version": "1.0"
    }
    return mock_point


@pytest.fixture
def mock_search_results(mock_scored_point):
    """Create mock search results"""
    return [mock_scored_point]


@pytest.fixture(autouse=True)
def setup_test_environment(monkeypatch):
    """Setup test environment variables"""
    monkeypatch.setenv("QDRANT_URL", "http://localhost:6333")
    monkeypatch.setenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("DEBUG", "true")


@pytest.fixture
def temp_env_file():
    """Create a temporary .env file for testing"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
        f.write("""
QDRANT_URL=http://localhost:6333
EMBEDDING_MODEL=all-MiniLM-L6-v2
LOG_LEVEL=DEBUG
DEBUG=true
SESSION_TIMEOUT_MINUTES=5
""")
        temp_file = f.name
    
    yield temp_file
    
    # Cleanup
    if os.path.exists(temp_file):
        os.unlink(temp_file)


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "unit: mark test as unit test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


# Async test utilities
class AsyncContextManager:
    """Helper class for testing async context managers"""
    
    def __init__(self, return_value=None):
        self.return_value = return_value
    
    async def __aenter__(self):
        return self.return_value
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass