---
name: "WMS Context API Development"
description: "RAG-powered context provider API for Playwright agents operating on Warehouse Management System"
---

## Purpose

Build a REST API that provides intelligent, context-aware guidance to Playwright agents executing complex workflows in a Warehouse Management System. The API combines workflow state tracking with RAG (Retrieval Augmented Generation) capabilities using Qdrant vector database to deliver precise, actionable guidance when agents encounter operational challenges or need procedural information.

## Core Principles

1. **Context-Aware Intelligence**: Deep integration of workflow state with documentation retrieval for precise guidance
2. **Production Ready**: Include security, testing, monitoring, and proper error handling for production deployments
3. **Type Safety First**: Leverage FastAPI's type safety and Pydantic validation throughout
4. **RAG Excellence**: Apply proven RAG patterns with Qdrant for high-quality document retrieval
5. **Comprehensive Testing**: Thorough API testing with realistic agent interaction scenarios

## ⚠️ Implementation Guidelines: Keep It Focused

**IMPORTANT**: Build a focused API that solves the specific problem. Don't over-engineer.

### What NOT to do:
- ❌ **Don't create complex ML pipelines** - Use proven embedding models (sentence-transformers)
- ❌ **Don't over-complicate the workflow engine** - Keep state tracking simple and focused
- ❌ **Don't add unnecessary authentication layers** - Start with API key auth, expand later
- ❌ **Don't build a UI** - This is an API-only project for agent consumption
- ❌ **Don't implement every possible workflow** - Start with inbound orders, expand incrementally

### What TO do:
- ✅ **Start with core RAG functionality** - Document storage, retrieval, and context synthesis
- ✅ **Implement essential workflow tracking** - Session management and step validation
- ✅ **Use proven tech stack** - FastAPI + Qdrant + sentence-transformers
- ✅ **Focus on agent use cases** - Design endpoints for agent consumption patterns
- ✅ **Test with realistic scenarios** - Use actual WMS workflow examples

### Key Question:
**"Does this feature directly help a Playwright agent make better decisions in the WMS?"**

If the answer is no, don't build it. Keep it focused on agent guidance.

---

## Goal

Create a REST API that serves as an intelligent context provider for Playwright agents, enabling them to:
- Query for guidance when stuck or uncertain during WMS workflow execution
- Understand workflow dependencies and prerequisites before taking actions
- Retrieve relevant procedural documentation based on current context
- Validate planned actions against business rules and workflow state
- Recover from errors with contextual guidance and alternative approaches

## Why

Current Playwright agents operating on WMS face critical limitations:
- **Lack of Context**: Agents cannot understand complex workflow dependencies (e.g., owner → project → warehouse relationships)
- **Static Knowledge**: Hard-coded agent logic becomes outdated as business procedures change
- **Poor Error Recovery**: When agents encounter issues, they cannot query for help or alternative approaches
- **Complex Prerequisites**: WMS operations require multiple prerequisite steps that agents struggle to navigate
- **Dynamic Business Rules**: Warehouse procedures change frequently, making static programming ineffective

This API solves these problems by providing dynamic, context-aware guidance that adapts to changing business rules and current workflow state.

## What

### API Type Classification
- [x] **Context Provider API**: Intelligent guidance system with RAG capabilities
- [x] **State Management API**: Workflow tracking and session management
- [x] **Documentation API**: Dynamic document storage and retrieval system
- [ ] **Workflow Orchestration**: Multi-agent coordination (future phase)

### Technology Requirements
- [x] **FastAPI**: Modern Python web framework with automatic API documentation
- [x] **Qdrant**: Vector database for semantic document search and retrieval
- [x] **sentence-transformers**: Embedding model for document vectorization
- [x] **Pydantic**: Data validation and serialization for type safety
- [x] **Convex**: Relational database for workflow state and session management

### External Integrations
- [ ] **Playwright Agent Communication**: HTTP REST interface for agent queries
- [ ] **WMS Integration**: Future direct integration with WMS APIs for real-time state
- [ ] **Authentication Service**: API key management and rate limiting
- [ ] **Monitoring Service**: Logging, metrics, and observability integration

### Success Criteria
- [ ] API responds to context queries within 200ms for 95% of requests
- [ ] RAG system achieves >80% relevance accuracy for document retrieval
- [ ] Workflow state tracking correctly manages multi-step processes
- [ ] Agent success rate improves from 60% to 90% with API guidance
- [ ] System handles 1000+ concurrent agent sessions
- [ ] API documentation is complete and testable via OpenAPI/Swagger

## All Needed Context

### Core API Architecture Research

```yaml
# FastAPI Best Practices
- url: https://fastapi.tiangolo.com/
  why: Official FastAPI documentation for REST API patterns
  content: Async patterns, dependency injection, middleware, testing

- url: https://fastapi.tiangolo.com/tutorial/testing/
  why: Comprehensive testing strategies for FastAPI applications
  content: TestClient usage, async testing, database testing patterns

- url: https://fastapi.tiangolo.com/advanced/security/
  why: Security patterns for production API deployment
  content: API key authentication, rate limiting, CORS configuration
```

### RAG Implementation Research

```yaml
# Qdrant Vector Database
- url: https://qdrant.tech/documentation/
  why: Vector database setup, collections, and search optimization
  content: Python client, embedding storage, similarity search, filtering

- url: https://qdrant.tech/documentation/frameworks/langchain/
  why: Integration patterns with Python ML frameworks
  content: Embedding workflows, collection management, performance tuning

# Sentence Transformers
- url: https://www.sbert.net/
  why: Embedding model selection and optimization for document retrieval  
  content: Model comparison, fine-tuning, batch processing patterns

# RAG Architecture Patterns
- query: "RAG implementation best practices FastAPI Qdrant"
  why: Production RAG system architecture and optimization
  content: Embedding strategies, retrieval scoring, context synthesis
```

### Database Design Research

```yaml
# Convex with FastAPI
- url: https://fastapi.tiangolo.com/tutorial/sql-databases/
  why: Database integration patterns with SQLAlchemy and async support
  content: Models, migrations, connection pooling, async operations

# Workflow State Management
- query: "workflow state management database design"
  why: Session tracking and multi-step process management patterns
  content: State machine design, session persistence, cleanup strategies  
```

### Agent Integration Patterns

```yaml
# API Design for Agent Consumption
- query: "REST API design for AI agent integration"
  why: Design patterns optimized for programmatic agent consumption
  content: Error handling, retry patterns, structured responses

# Context Engineering for Agents
- query: "context engineering AI agents structured guidance"
  why: How to structure API responses for optimal agent understanding
  content: Response formatting, confidence scoring, action prioritization
```

## Implementation Blueprint

### Technology Research Phase

**RESEARCH REQUIRED - Complete before implementation:**

✅ **FastAPI Framework Deep Dive:**
- [ ] Async request handling and performance optimization
- [ ] Dependency injection for database connections and services
- [ ] Middleware for logging, authentication, and error handling
- [ ] Testing patterns with TestClient and async testing
- [ ] Production deployment with Uvicorn and containerization

✅ **Qdrant Vector Database Integration:**
- [ ] Collection setup and configuration for document embeddings
- [ ] Python client integration and connection management
- [ ] Search optimization and filtering strategies
- [ ] Batch operations for document ingestion
- [ ] Performance tuning and scaling considerations  

✅ **RAG System Architecture:**
- [ ] Embedding model selection and evaluation (sentence-transformers)
- [ ] Document chunking and preprocessing strategies
- [ ] Retrieval scoring and relevance ranking
- [ ] Context synthesis from multiple document sources
- [ ] Response generation and confidence scoring

### API Implementation Plan

```yaml
Implementation Task 1 - Core API Foundation:
  CREATE FastAPI project structure:
    - main.py: FastAPI application with middleware and routes
    - models/: Pydantic models for request/response validation
    - services/: Business logic separation (RAG, workflow, database)
    - database/: Convex models and connection management
    - config.py: Environment-based configuration management
    - tests/: Comprehensive test suite with fixtures

Implementation Task 2 - RAG System Development:
  IMPLEMENT core RAG functionality:
    - services/rag_service.py: Document embedding and retrieval logic
    - services/qdrant_client.py: Vector database client and operations
    - Document preprocessing and chunking pipeline
    - Semantic search with similarity scoring
    - Context synthesis and response generation

Implementation Task 3 - Workflow State Management:
  DEVELOP workflow tracking system:
    - models/workflow.py: Workflow definitions and state models
    - services/workflow_service.py: Session management and state tracking
    - database/workflow_tables.py: Convex schema for sessions
    - Step validation and prerequisite checking
    - Session persistence and cleanup mechanisms

Implementation Task 4 - Core API Endpoints:
  CREATE essential API routes:
    - POST /context/query: Main agent query endpoint with RAG
    - POST /workflow/{type}/start: Initialize workflow sessions
    - POST /workflow/{type}/step/{step}/complete: Step completion tracking
    - POST /documentation: Add/update documents in RAG system
    - GET /health: Health check and system status
    - GET /docs: OpenAPI documentation endpoint

Implementation Task 5 - Testing and Validation:
  IMPLEMENT comprehensive testing:
    - Unit tests for all services and business logic
    - Integration tests with TestClient for API endpoints
    - RAG system testing with sample documents and queries
    - Workflow state management testing with realistic scenarios
    - Performance testing for response times and concurrency
    - Error handling and edge case validation

Implementation Task 6 - Production Readiness:
  SETUP production configuration:
    - Environment variable management for secrets
    - Database connection pooling and migration scripts
    - Logging, monitoring, and metrics collection
    - API rate limiting and authentication middleware
    - Docker containerization and deployment scripts
    - CI/CD pipeline for testing and deployment
```

## Validation Loop

### Level 1: API Foundation Validation

```bash
# Verify FastAPI application starts correctly
cd wms_context_api
python -m uvicorn main:app --reload
curl http://localhost:8000/health
curl http://localhost:8000/docs

# Test basic API structure
python -c "
from main import app
print(f'Routes: {len(app.routes)}')
print('OpenAPI schema generated successfully')
"

# Expected: API starts, health check passes, OpenAPI docs accessible
# If failing: Debug FastAPI configuration and routing setup
```

### Level 2: RAG System Validation

```bash
# Test Qdrant connection and collection setup
python -c "
from services.qdrant_client import QdrantClient
client = QdrantClient()
collections = client.get_collections()
print(f'Collections: {collections}')
"

# Test document embedding and retrieval
python -c "
from services.rag_service import RAGService
rag = RAGService()
# Add test document
rag.add_document('test_doc', 'Sample WMS procedure content')
# Test retrieval
results = rag.search('WMS procedure', limit=5)
print(f'Search results: {len(results)}')
"

# Expected: Qdrant connection works, embeddings generated, search returns results  
# If failing: Debug vector database setup and embedding pipeline
```

### Level 3: Workflow Management Validation

```bash
# Test workflow session management
curl -X POST "http://localhost:8000/workflow/inbound_order/start" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "test_session_123"}'

# Test step completion
curl -X POST "http://localhost:8000/workflow/inbound_order/step/select_owner/complete" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "test_session_123", "step_data": {"owner_id": "ACME_001"}}'

# Test context query with workflow state
curl -X POST "http://localhost:8000/context/query" \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_type": "inbound_order",
    "current_step": "select_project", 
    "question": "How do I select the right project?",
    "session_id": "test_session_123"
  }'

# Expected: Workflow sessions created, state tracked, context queries return guidance
# If failing: Debug workflow state management and session persistence
```

### Level 4: End-to-End Agent Simulation

```bash
# Run comprehensive test suite
python -m pytest tests/ -v --cov=./ --cov-report=html

# Test realistic agent workflow simulation
python tests/test_agent_simulation.py

# Performance testing
python -c "
import asyncio
import aiohttp
import time

async def test_concurrent_requests():
    start_time = time.time()
    async with aiohttp.ClientSession() as session:
        tasks = []
        for i in range(100):
            task = session.post('http://localhost:8000/context/query', 
                              json={'workflow_type': 'inbound_order', 'question': f'test query {i}', 'session_id': f'session_{i}'})
            tasks.append(task)
        responses = await asyncio.gather(*tasks)
    end_time = time.time()
    print(f'100 concurrent requests completed in {end_time - start_time:.2f} seconds')

asyncio.run(test_concurrent_requests())
"

# Expected: All tests pass, agent simulation successful, performance meets requirements
# If failing: Optimize bottlenecks and fix integration issues
```

## Final Validation Checklist

### Core API Functionality

- [ ] FastAPI application with proper async patterns and middleware
- [ ] Qdrant integration with document embedding and semantic search
- [ ] Convex integration for workflow state and session management
- [ ] All core endpoints implemented with proper request/response validation
- [ ] Comprehensive error handling and logging throughout the system
- [ ] OpenAPI documentation complete and testable

### RAG System Excellence

- [ ] Document ingestion pipeline with preprocessing and chunking
- [ ] Semantic search with relevance scoring and filtering
- [ ] Context synthesis combining multiple document sources
- [ ] Response generation with confidence scoring
- [ ] Performance optimization for sub-200ms response times

### Production Readiness

- [ ] Environment configuration with secure secret management
- [ ] Database migrations and connection pooling configured
- [ ] Monitoring, logging, and metrics collection implemented
- [ ] API authentication and rate limiting in place
- [ ] Docker containerization and deployment scripts ready
- [ ] Comprehensive test coverage with realistic agent scenarios

---

## Anti-Patterns to Avoid

### API Development

- ❌ Don't skip async patterns - FastAPI performance depends on proper async usage
- ❌ Don't ignore request validation - always use Pydantic models for type safety
- ❌ Don't forget error handling - implement proper HTTP status codes and error responses
- ❌ Don't skip API versioning - plan for future API evolution from the start
- ❌ Don't ignore database connection management - use proper pooling and cleanup

### RAG System Development

- ❌ Don't use inappropriate embedding models - research and test model performance
- ❌ Don't ignore document preprocessing - chunk size and quality affect retrieval
- ❌ Don't skip relevance scoring - implement proper similarity thresholds
- ❌ Don't forget context synthesis - combine multiple sources intelligently
- ❌ Don't ignore vector database optimization - tune Qdrant for your use case

### Production Deployment

- ❌ Don't hardcode configuration - use environment variables for all settings
- ❌ Don't skip monitoring - implement logging and metrics from the start  
- ❌ Don't ignore security - validate inputs and implement proper authentication
- ❌ Don't forget performance testing - validate under realistic load conditions
- ❌ Don't skip backup strategies - plan for data persistence and recovery

**IMPLEMENTATION STATUS: [READY TO BEGIN]** - Begin implementation following the research and validation plan above.