import logging
from typing import List, Dict, Any, Optional
from qdrant_client.models import ScoredPoint

from models.context import ContextQuery, ContextResponse, WorkflowType
from models.workflow import WorkflowSession

logger = logging.getLogger(__name__)


class ContextService:
    """Service for synthesizing contextual responses from search results and workflow state"""
    
    def __init__(self):
        """Initialize context service"""
        logger.info("Context service initialized")
    
    async def synthesize_response(
        self,
        query: ContextQuery,
        workflow_state: Optional[WorkflowSession],
        documents: List[ScoredPoint]
    ) -> ContextResponse:
        """
        Synthesize a contextual response from search results and workflow state
        
        Args:
            query: Original context query from agent
            workflow_state: Current workflow session state (if available)
            documents: Search results from document service
            
        Returns:
            Synthesized context response
        """
        try:
            logger.info(f"Synthesizing response for query: {query.question}")
            
            # Calculate overall confidence based on search results
            confidence = self._calculate_confidence(documents, query)
            
            # Generate main guidance text
            guidance = self._generate_guidance(query, documents, workflow_state)
            
            # Generate next steps
            next_steps = self._generate_next_steps(query, workflow_state, documents)
            
            # Extract document references
            references = self._extract_references(documents)
            
            # Generate workflow-specific hints
            workflow_hints = self._generate_workflow_hints(query, workflow_state, documents)
            
            # Generate error recovery suggestions
            error_recovery = self._generate_error_recovery(query, workflow_state)
            
            # Prepare metadata
            metadata = self._prepare_metadata(query, documents, workflow_state)
            
            response = ContextResponse(
                guidance=guidance,
                confidence=confidence,
                next_steps=next_steps,
                references=references,
                workflow_hints=workflow_hints,
                error_recovery=error_recovery,
                metadata=metadata
            )
            
            logger.info(f"Generated response with confidence: {confidence:.2f}")
            return response
            
        except Exception as e:
            logger.error(f"Error synthesizing response: {e}")
            # Return a fallback response
            return self._create_fallback_response(query)
    
    def _calculate_confidence(self, documents: List[ScoredPoint], query: ContextQuery) -> float:
        """
        Calculate confidence score based on search results quality
        
        Args:
            documents: Search results
            query: Original query
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not documents:
            return 0.1  # Very low confidence with no documents
        
        # Base confidence on highest similarity score
        max_score = max(doc.score for doc in documents)
        
        # Adjust confidence based on number of relevant documents
        num_documents = len(documents)
        document_factor = min(num_documents / 3, 1.0)  # Optimal around 3+ documents
        
        # Adjust confidence based on workflow type matching
        workflow_match_factor = self._calculate_workflow_match_factor(documents, query)
        
        # Combine factors
        base_confidence = max_score * 0.7  # Primary weight on similarity
        adjusted_confidence = base_confidence + (document_factor * 0.2) + (workflow_match_factor * 0.1)
        
        # Ensure confidence is between 0.0 and 1.0
        return max(0.0, min(1.0, adjusted_confidence))
    
    def _calculate_workflow_match_factor(self, documents: List[ScoredPoint], query: ContextQuery) -> float:
        """
        Calculate bonus confidence factor based on workflow type matching
        """
        if not documents:
            return 0.0
        
        matching_docs = 0
        for doc in documents:
            doc_workflows = doc.payload.get("workflow_types", [])
            if query.workflow_type.value in doc_workflows:
                matching_docs += 1
        
        return matching_docs / len(documents)
    
    def _generate_guidance(
        self, 
        query: ContextQuery, 
        documents: List[ScoredPoint], 
        workflow_state: Optional[WorkflowSession]
    ) -> str:
        """
        Generate the main guidance text
        """
        if not documents:
            return self._generate_fallback_guidance(query, workflow_state)
        
        # Start with the most relevant document
        primary_doc = documents[0]
        primary_content = primary_doc.payload.get("content", "")
        
        # Create guidance based on document content and context
        guidance_parts = []
        
        # Add workflow context if available
        if workflow_state:
            guidance_parts.append(
                f"For your {workflow_state.workflow_type.value} workflow at step '{workflow_state.current_step}':"
            )
        
        # Add main guidance from most relevant document
        # Extract relevant portion of content (first 300 chars as example)
        relevant_content = self._extract_relevant_content(primary_content, query.question)
        guidance_parts.append(relevant_content)
        
        # Add additional context from other documents if available
        if len(documents) > 1:
            additional_info = self._extract_additional_context(documents[1:], query)
            if additional_info:
                guidance_parts.append(f"Additionally: {additional_info}")
        
        return " ".join(guidance_parts)
    
    def _generate_fallback_guidance(
        self, 
        query: ContextQuery, 
        workflow_state: Optional[WorkflowSession]
    ) -> str:
        """
        Generate fallback guidance when no documents are found
        """
        workflow_type = query.workflow_type.value
        current_step = query.current_step or "current step"
        
        return (
            f"I don't have specific documentation for your question about {workflow_type} "
            f"at {current_step}. Please check with your system administrator or refer to "
            f"the main {workflow_type} documentation for guidance on: {query.question}"
        )
    
    def _extract_relevant_content(self, content: str, question: str) -> str:
        """
        Extract the most relevant portion of document content for the question
        """
        # Simple implementation: return first 300 characters
        # In a more sophisticated implementation, this could use NLP to find
        # the most relevant sentences based on the question
        
        if len(content) <= 300:
            return content
        
        # Try to end at a sentence boundary
        truncated = content[:300]
        last_period = truncated.rfind('.')
        if last_period > 200:  # Only if we find a period reasonably close to the end
            return truncated[:last_period + 1]
        
        return truncated + "..."
    
    def _extract_additional_context(self, documents: List[ScoredPoint], query: ContextQuery) -> str:
        """
        Extract additional context information from secondary documents
        """
        if not documents:
            return ""
        
        additional_points = []
        for doc in documents[:2]:  # Use up to 2 additional documents
            content = doc.payload.get("content", "")
            title = doc.payload.get("title", "")
            
            # Extract a key sentence or concept
            # This is a simplified implementation
            if len(content) > 100:
                first_sentence = content.split('.')[0] + '.'
                if len(first_sentence) < 150:
                    additional_points.append(first_sentence)
        
        return " ".join(additional_points[:2])  # Limit to avoid overwhelming response
    
    def _generate_next_steps(
        self, 
        query: ContextQuery, 
        workflow_state: Optional[WorkflowSession], 
        documents: List[ScoredPoint]
    ) -> List[str]:
        """
        Generate suggested next steps based on context
        """
        next_steps = []
        
        # Add workflow-specific next steps
        if workflow_state:
            workflow_steps = self._get_workflow_specific_steps(workflow_state, query)
            next_steps.extend(workflow_steps)
        
        # Add document-based suggestions
        if documents:
            doc_steps = self._extract_steps_from_documents(documents, query)
            next_steps.extend(doc_steps)
        
        # Add generic fallback steps if nothing specific found
        if not next_steps:
            next_steps = self._get_generic_steps(query)
        
        return next_steps[:5]  # Limit to 5 steps to avoid overwhelming
    
    def _get_workflow_specific_steps(
        self, 
        workflow_state: WorkflowSession, 
        query: ContextQuery
    ) -> List[str]:
        """
        Get workflow-specific next steps
        """
        current_step = workflow_state.current_step
        workflow_type = workflow_state.workflow_type
        
        # Define step-specific actions for different workflows
        step_actions = {
            WorkflowType.INBOUND_ORDER: {
                "select_owner": [
                    "Open the Owner dropdown menu",
                    "Review available owners for your delivery",
                    "Select the owner that matches your documentation"
                ],
                "select_project": [
                    "Navigate to the Project selection screen",
                    "Choose the project associated with this order",
                    "Verify project details match your requirements"
                ],
                "select_warehouse": [
                    "Access the Warehouse selection interface",
                    "Select the appropriate warehouse location",
                    "Confirm warehouse capacity and availability"
                ]
            },
            WorkflowType.OUTBOUND_ORDER: {
                "select_items": [
                    "Open the Item selection interface",
                    "Choose items for the outbound order",
                    "Verify item availability and quantities"
                ]
            }
        }
        
        return step_actions.get(workflow_type, {}).get(current_step, [])
    
    def _extract_steps_from_documents(
        self, 
        documents: List[ScoredPoint], 
        query: ContextQuery
    ) -> List[str]:
        """
        Extract actionable steps from document content
        """
        steps = []
        
        # Look for numbered lists, bullet points, or step-by-step instructions
        for doc in documents[:2]:  # Check top 2 documents
            content = doc.payload.get("content", "")
            
            # Simple pattern matching for steps (this could be more sophisticated)
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                # Look for numbered steps or bullet points
                if (line.startswith(('1.', '2.', '3.', '•', '-', '*')) or 
                    'click' in line.lower() or 'select' in line.lower()):
                    if len(line) < 100:  # Reasonable step length
                        steps.append(line)
                        if len(steps) >= 3:  # Limit steps from documents
                            break
        
        return steps
    
    def _get_generic_steps(self, query: ContextQuery) -> List[str]:
        """
        Get generic fallback steps when no specific steps are available
        """
        return [
            f"Review the current {query.workflow_type.value} interface",
            "Check for any error messages or validation issues",
            "Consult the help documentation for this workflow",
            "Contact support if the issue persists"
        ]
    
    def _extract_references(self, documents: List[ScoredPoint]) -> List[str]:
        """
        Extract document titles as references
        """
        references = []
        for doc in documents:
            title = doc.payload.get("title")
            if title:
                references.append(title)
        
        return references
    
    def _generate_workflow_hints(
        self, 
        query: ContextQuery, 
        workflow_state: Optional[WorkflowSession], 
        documents: List[ScoredPoint]
    ) -> Optional[Dict[str, Any]]:
        """
        Generate workflow-specific hints and tips
        """
        hints = {}
        
        # Add validation rules based on workflow type
        if query.workflow_type == WorkflowType.INBOUND_ORDER:
            hints["validation_rules"] = [
                "Owner must be active and have capacity",
                "Project must be associated with the selected owner",
                "Warehouse must have available space"
            ]
            hints["common_errors"] = [
                "Selecting inactive owner",
                "Wrong project for order type",
                "Insufficient warehouse capacity"
            ]
        
        # Add step-specific tips
        if workflow_state and workflow_state.current_step:
            step_tips = self._get_step_specific_tips(workflow_state.current_step, query.workflow_type)
            if step_tips:
                hints["step_tips"] = step_tips
        
        # Add document-based hints
        if documents:
            doc_hints = self._extract_hints_from_documents(documents)
            if doc_hints:
                hints.update(doc_hints)
        
        return hints if hints else None
    
    def _get_step_specific_tips(self, step: str, workflow_type: WorkflowType) -> List[str]:
        """
        Get tips specific to a workflow step
        """
        tips_map = {
            "select_owner": [
                "Check the owner code against your delivery documentation",
                "Ensure the owner has sufficient capacity for your order"
            ],
            "select_project": [
                "Projects are linked to specific owners",
                "Verify project status is active before selection"
            ],
            "select_warehouse": [
                "Consider proximity to delivery location",
                "Check warehouse operating hours"
            ]
        }
        
        return tips_map.get(step, [])
    
    def _extract_hints_from_documents(self, documents: List[ScoredPoint]) -> Dict[str, Any]:
        """
        Extract hints and tips from document content
        """
        hints = {}
        
        # Look for common hint patterns in documents
        for doc in documents:
            content = doc.payload.get("content", "")
            
            # Look for warning or note patterns
            if "warning" in content.lower() or "caution" in content.lower():
                # Extract warnings (simplified)
                warnings = []
                lines = content.split('\n')
                for line in lines:
                    if any(word in line.lower() for word in ['warning', 'caution', 'important']):
                        warnings.append(line.strip())
                
                if warnings:
                    hints["warnings"] = warnings[:2]  # Limit to 2 warnings
        
        return hints
    
    def _generate_error_recovery(
        self, 
        query: ContextQuery, 
        workflow_state: Optional[WorkflowSession]
    ) -> Optional[List[str]]:
        """
        Generate error recovery suggestions
        """
        recovery_steps = []
        
        # Generic recovery steps based on workflow type
        if query.workflow_type == WorkflowType.INBOUND_ORDER:
            recovery_steps = [
                "If owner selection fails, verify the owner is active in the system",
                "If project is unavailable, contact the warehouse manager",
                "For capacity issues, check alternative warehouse locations"
            ]
        elif query.workflow_type == WorkflowType.OUTBOUND_ORDER:
            recovery_steps = [
                "If items are unavailable, check inventory levels",
                "For allocation issues, verify order priority settings",
                "Contact inventory management for urgent orders"
            ]
        
        # Add session-specific recovery if available
        if workflow_state and workflow_state.current_step:
            step_recovery = self._get_step_recovery(workflow_state.current_step)
            recovery_steps.extend(step_recovery)
        
        return recovery_steps if recovery_steps else None
    
    def _get_step_recovery(self, step: str) -> List[str]:
        """
        Get recovery steps specific to a workflow step
        """
        recovery_map = {
            "select_owner": [
                "Refresh the owner list if it appears outdated",
                "Check with administrator if no owners are available"
            ],
            "select_project": [
                "Verify project permissions if access is denied",
                "Contact project manager for project-specific issues"
            ]
        }
        
        return recovery_map.get(step, [])
    
    def _prepare_metadata(
        self, 
        query: ContextQuery, 
        documents: List[ScoredPoint], 
        workflow_state: Optional[WorkflowSession]
    ) -> Dict[str, Any]:
        """
        Prepare metadata about the response
        """
        metadata = {
            "query_workflow_type": query.workflow_type.value,
            "documents_found": len(documents),
            "has_workflow_state": workflow_state is not None,
            "response_generated_at": "UTC_timestamp_would_go_here"
        }
        
        if documents:
            metadata["top_document_score"] = documents[0].score
            metadata["document_types"] = list(set(
                doc.payload.get("document_type") for doc in documents
            ))
        
        if workflow_state:
            metadata["current_workflow_step"] = workflow_state.current_step
            metadata["workflow_status"] = workflow_state.status.value
        
        return metadata
    
    def _create_fallback_response(self, query: ContextQuery) -> ContextResponse:
        """
        Create a fallback response when synthesis fails
        """
        return ContextResponse(
            guidance=(
                f"I apologize, but I encountered an issue processing your question about "
                f"{query.workflow_type.value}. Please try rephrasing your question or "
                f"consult the system documentation."
            ),
            confidence=0.1,
            next_steps=[
                "Try rephrasing your question",
                "Check the system documentation",
                "Contact technical support"
            ],
            references=[],
            error_recovery=[
                "Verify your network connection",
                "Try again in a few moments",
                "Contact system administrator if the issue persists"
            ],
            metadata={"error": "synthesis_failed", "query_type": query.workflow_type.value}
        )