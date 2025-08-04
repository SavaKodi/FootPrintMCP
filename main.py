from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from typing import Optional

from models.context import ContextQuery, ContextResponse
from models.workflow import WorkflowStartRequest, WorkflowStartResponse, WorkflowStepRequest
from models.documents import Document, DocumentResponse
from services.qdrant_service import QdrantService
from services.embedding_service import EmbeddingService
from services.document_service import DocumentService
from services.workflow_service import WorkflowService
from services.context_service import ContextService
from config.settings import Settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global service instances
qdrant_service: Optional[QdrantService] = None
embedding_service: Optional[EmbeddingService] = None
document_service: Optional[DocumentService] = None
workflow_service: Optional[WorkflowService] = None
context_service: Optional[ContextService] = None
settings: Optional[Settings] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup and cleanup on shutdown"""
    global qdrant_service, embedding_service, document_service, workflow_service, context_service, settings
    
    try:
        # Initialize configuration
        settings = Settings()
        logger.info("Loading configuration...")
        
        # Initialize services
        logger.info("Initializing services...")
        qdrant_service = QdrantService(settings.qdrant_url)
        embedding_service = EmbeddingService(settings.embedding_model)
        document_service = DocumentService(qdrant_service, embedding_service)
        workflow_service = WorkflowService()
        context_service = ContextService()
        
        # Setup Qdrant collection
        logger.info("Setting up Qdrant collection...")
        await qdrant_service.setup_collection()
        
        logger.info("All services initialized successfully")
        
        yield
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise
    finally:
        # Cleanup if needed
        logger.info("Shutting down services...")


# Initialize FastAPI app with lifespan events
app = FastAPI(
    title="WMS Context API",
    description="RAG-powered context provider API for Playwright agents operating on Warehouse Management System",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency to get services
def get_document_service() -> DocumentService:
    if document_service is None:
        raise HTTPException(status_code=503, detail="Document service not initialized")
    return document_service


def get_workflow_service() -> WorkflowService:
    if workflow_service is None:
        raise HTTPException(status_code=503, detail="Workflow service not initialized")
    return workflow_service


def get_context_service() -> ContextService:
    if context_service is None:
        raise HTTPException(status_code=503, detail="Context service not initialized")
    return context_service


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test Qdrant connection
        if qdrant_service:
            await qdrant_service.health_check()
        
        return {
            "status": "healthy",
            "services": {
                "qdrant": "connected",
                "embedding": "loaded",
                "api": "running"
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")


# Main context query endpoint
@app.post("/context/query", response_model=ContextResponse)
async def query_context(
    request: ContextQuery,
    doc_service: DocumentService = Depends(get_document_service),
    workflow_service: WorkflowService = Depends(get_workflow_service),
    context_service: ContextService = Depends(get_context_service)
):
    """
    Main endpoint for Playwright agents to query for contextual guidance.
    Combines semantic search with workflow state for intelligent responses.
    """
    try:
        logger.info(f"Context query: {request.question} for workflow {request.workflow_type}")
        
        # Get workflow state if session provided
        workflow_state = None
        if request.session_id:
            workflow_state = workflow_service.get_session(request.session_id)
        
        # Semantic search in Qdrant
        search_results = await doc_service.search_documents(
            query=request.question,
            workflow_type=request.workflow_type,
            limit=5
        )
        
        # Synthesize context-aware response
        response = await context_service.synthesize_response(
            query=request,
            workflow_state=workflow_state,
            documents=search_results
        )
        
        logger.info(f"Generated response with confidence: {response.confidence}")
        return response
        
    except Exception as e:
        logger.error(f"Error processing context query: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process query: {str(e)}")


# Workflow management endpoints
@app.post("/workflow/{workflow_type}/start", response_model=WorkflowStartResponse)
async def start_workflow(
    workflow_type: str,
    request: WorkflowStartRequest = None,
    workflow_service: WorkflowService = Depends(get_workflow_service)
):
    """Initialize a new workflow session"""
    try:
        session = workflow_service.create_session(workflow_type)
        logger.info(f"Started workflow session: {session.session_id}")
        
        return WorkflowStartResponse(
            session_id=session.session_id,
            workflow_type=session.workflow_type,
            current_step=session.current_step,
            status="started"
        )
        
    except Exception as e:
        logger.error(f"Error starting workflow: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start workflow: {str(e)}")


@app.post("/workflow/{workflow_type}/step/{step}/complete")
async def complete_workflow_step(
    workflow_type: str,
    step: str,
    request: WorkflowStepRequest,
    workflow_service: WorkflowService = Depends(get_workflow_service)
):
    """Mark a workflow step as complete and update session state"""
    try:
        session = workflow_service.complete_step(
            session_id=request.session_id,
            step=step,
            step_data=request.step_data
        )
        
        logger.info(f"Completed step {step} for session {request.session_id}")
        
        return {
            "session_id": session.session_id,
            "completed_step": step,
            "current_step": session.current_step,
            "status": "step_completed"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error completing workflow step: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to complete step: {str(e)}")


# Document management endpoints
@app.post("/documents", response_model=DocumentResponse)
async def add_document(
    document: Document,
    doc_service: DocumentService = Depends(get_document_service)
):
    """Add or update a document in the knowledge base"""
    try:
        await doc_service.add_document(document)
        logger.info(f"Added document: {document.id}")
        
        return DocumentResponse(
            document_id=document.id,
            status="added",
            message="Document successfully added to knowledge base"
        )
        
    except Exception as e:
        logger.error(f"Error adding document: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to add document: {str(e)}")


@app.get("/documents/search")
async def search_documents(
    query: str,
    workflow_type: Optional[str] = None,
    limit: int = 5,
    doc_service: DocumentService = Depends(get_document_service)
):
    """Search documents using semantic similarity"""
    try:
        results = await doc_service.search_documents(
            query=query,
            workflow_type=workflow_type,
            limit=limit
        )
        
        return {
            "query": query,
            "results": [
                {
                    "document_id": result.id,
                    "title": result.payload.get("title"),
                    "content": result.payload.get("content")[:200] + "..." if len(result.payload.get("content", "")) > 200 else result.payload.get("content"),
                    "similarity_score": result.score,
                    "workflow_types": result.payload.get("workflow_types", [])
                }
                for result in results
            ]
        }
        
    except Exception as e:
        logger.error(f"Error searching documents: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to search documents: {str(e)}")


# Root endpoint
@app.get("/")
async def root():
    """API root endpoint with basic information"""
    return {
        "name": "WMS Context API",
        "version": "1.0.0",
        "description": "RAG-powered context provider for Warehouse Management System agents",
        "docs_url": "/docs",
        "health_url": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )