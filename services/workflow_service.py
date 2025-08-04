import logging
import uuid
from typing import Dict, Optional, List, Any
from datetime import datetime, timedelta
from threading import Lock

from models.workflow import WorkflowSession, WorkflowType, WorkflowStatus

logger = logging.getLogger(__name__)


class WorkflowService:
    """Service for managing workflow sessions in memory"""
    
    def __init__(self, session_timeout_minutes: int = 60):
        """
        Initialize workflow service
        
        Args:
            session_timeout_minutes: Session timeout in minutes
        """
        self.sessions: Dict[str, WorkflowSession] = {}
        self.session_timeout = timedelta(minutes=session_timeout_minutes)
        self.lock = Lock()  # Thread safety for concurrent access
        
        logger.info(f"Workflow service initialized with {session_timeout_minutes}min timeout")
    
    def create_session(
        self, 
        workflow_type: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> WorkflowSession:
        """
        Create a new workflow session
        
        Args:
            workflow_type: Type of workflow to start
            metadata: Optional metadata for the session
            
        Returns:
            New WorkflowSession object
        """
        try:
            # Validate workflow type
            workflow_enum = WorkflowType(workflow_type)
        except ValueError:
            raise ValueError(f"Invalid workflow type: {workflow_type}")
        
        with self.lock:
            # Generate unique session ID
            session_id = f"wf_{uuid.uuid4().hex[:8]}_{workflow_type}"
            
            # Get initial step for workflow type
            initial_step = self._get_initial_step(workflow_enum)
            
            # Create session
            session = WorkflowSession(
                session_id=session_id,
                workflow_type=workflow_enum,
                current_step=initial_step,
                status=WorkflowStatus.STARTED,
                metadata=metadata or {}
            )
            
            # Store session
            self.sessions[session_id] = session
            
            logger.info(f"Created workflow session: {session_id} ({workflow_type})")
            return session
    
    def get_session(self, session_id: str) -> Optional[WorkflowSession]:
        """
        Retrieve a workflow session by ID
        
        Args:
            session_id: ID of the session to retrieve
            
        Returns:
            WorkflowSession if found and not expired, None otherwise
        """
        with self.lock:
            session = self.sessions.get(session_id)
            
            if not session:
                logger.warning(f"Session not found: {session_id}")
                return None
            
            # Check if session has expired
            if self._is_session_expired(session):
                logger.info(f"Session expired: {session_id}")
                self._remove_session(session_id)
                return None
            
            return session
    
    def complete_step(
        self, 
        session_id: str, 
        step: str, 
        step_data: Optional[Dict[str, Any]] = None
    ) -> WorkflowSession:
        """
        Mark a step as complete and advance the workflow
        
        Args:
            session_id: ID of the workflow session
            step: Name of the step to complete
            step_data: Data collected during step completion
            
        Returns:
            Updated WorkflowSession
            
        Raises:
            ValueError: If session not found or step invalid
        """
        with self.lock:
            session = self.get_session(session_id)
            if not session:
                raise ValueError(f"Session not found: {session_id}")
            
            # Validate that this is the current step
            if session.current_step != step and step != "completed":
                logger.warning(
                    f"Step mismatch for session {session_id}: "
                    f"expected {session.current_step}, got {step}"
                )
            
            # Complete the step
            next_step = session.complete_step(step, step_data)
            
            # Update session status based on next step
            if next_step == "completed":
                session.status = WorkflowStatus.COMPLETED
                logger.info(f"Workflow completed: {session_id}")
            else:
                session.status = WorkflowStatus.IN_PROGRESS
            
            # Update the stored session
            self.sessions[session_id] = session
            
            logger.info(f"Completed step '{step}' for session {session_id}, next: {next_step}")
            return session
    
    def update_session_status(
        self, 
        session_id: str, 
        status: WorkflowStatus
    ) -> Optional[WorkflowSession]:
        """
        Update the status of a workflow session
        
        Args:
            session_id: ID of the session to update
            status: New status
            
        Returns:
            Updated session or None if not found
        """
        with self.lock:
            session = self.get_session(session_id)
            if not session:
                return None
            
            session.status = status
            session.updated_at = datetime.utcnow()
            
            self.sessions[session_id] = session
            
            logger.info(f"Updated session {session_id} status to {status.value}")
            return session
    
    def pause_session(self, session_id: str) -> Optional[WorkflowSession]:
        """
        Pause a workflow session
        
        Args:
            session_id: ID of the session to pause
            
        Returns:
            Updated session or None if not found
        """
        return self.update_session_status(session_id, WorkflowStatus.PAUSED)
    
    def resume_session(self, session_id: str) -> Optional[WorkflowSession]:
        """
        Resume a paused workflow session
        
        Args:
            session_id: ID of the session to resume
            
        Returns:
            Updated session or None if not found
        """
        return self.update_session_status(session_id, WorkflowStatus.IN_PROGRESS)
    
    def cancel_session(self, session_id: str) -> Optional[WorkflowSession]:
        """
        Cancel a workflow session
        
        Args:
            session_id: ID of the session to cancel
            
        Returns:
            Updated session or None if not found
        """
        return self.update_session_status(session_id, WorkflowStatus.CANCELLED)
    
    def delete_session(self, session_id: str) -> bool:
        """
        Delete a workflow session
        
        Args:
            session_id: ID of the session to delete
            
        Returns:
            True if deleted, False if not found
        """
        with self.lock:
            return self._remove_session(session_id)
    
    def list_sessions(
        self, 
        workflow_type: Optional[str] = None,
        status: Optional[WorkflowStatus] = None
    ) -> List[WorkflowSession]:
        """
        List workflow sessions with optional filtering
        
        Args:
            workflow_type: Filter by workflow type
            status: Filter by status
            
        Returns:
            List of matching sessions
        """
        with self.lock:
            # Clean up expired sessions first
            self._cleanup_expired_sessions()
            
            sessions = list(self.sessions.values())
            
            # Apply filters
            if workflow_type:
                try:
                    workflow_enum = WorkflowType(workflow_type)
                    sessions = [s for s in sessions if s.workflow_type == workflow_enum]
                except ValueError:
                    logger.warning(f"Invalid workflow type filter: {workflow_type}")
                    return []
            
            if status:
                sessions = [s for s in sessions if s.status == status]
            
            return sessions
    
    def get_session_stats(self) -> Dict[str, Any]:
        """
        Get statistics about current sessions
        
        Returns:
            Dictionary with session statistics
        """
        with self.lock:
            # Clean up expired sessions first
            self._cleanup_expired_sessions()
            
            total_sessions = len(self.sessions)
            
            # Count by status
            status_counts = {}
            for status in WorkflowStatus:
                status_counts[status.value] = sum(
                    1 for s in self.sessions.values() if s.status == status
                )
            
            # Count by workflow type
            workflow_counts = {}
            for workflow_type in WorkflowType:
                workflow_counts[workflow_type.value] = sum(
                    1 for s in self.sessions.values() if s.workflow_type == workflow_type
                )
            
            return {
                "total_sessions": total_sessions,
                "status_breakdown": status_counts,
                "workflow_breakdown": workflow_counts,
                "session_timeout_minutes": self.session_timeout.total_seconds() / 60
            }
    
    def _get_initial_step(self, workflow_type: WorkflowType) -> str:
        """
        Get the initial step for a workflow type
        
        Args:
            workflow_type: Type of workflow
            
        Returns:
            Name of the initial step
        """
        initial_steps = {
            WorkflowType.INBOUND_ORDER: "select_owner",
            WorkflowType.OUTBOUND_ORDER: "select_items",
            WorkflowType.INVENTORY_COUNT: "select_location",
            WorkflowType.PRODUCT_RECEIVING: "scan_product",
            WorkflowType.ORDER_PICKING: "select_order"
        }
        
        return initial_steps.get(workflow_type, "start")
    
    def _is_session_expired(self, session: WorkflowSession) -> bool:
        """
        Check if a session has expired
        
        Args:
            session: Session to check
            
        Returns:
            True if expired, False otherwise
        """
        if not session.updated_at:
            return False
        
        return datetime.utcnow() - session.updated_at > self.session_timeout
    
    def _remove_session(self, session_id: str) -> bool:
        """
        Remove a session from storage (internal method, assumes lock is held)
        
        Args:
            session_id: ID of session to remove
            
        Returns:
            True if removed, False if not found
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Removed session: {session_id}")
            return True
        return False
    
    def _cleanup_expired_sessions(self):
        """
        Remove expired sessions (internal method, assumes lock is held)
        """
        current_time = datetime.utcnow()
        expired_sessions = []
        
        for session_id, session in self.sessions.items():
            if session.updated_at and current_time - session.updated_at > self.session_timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            self._remove_session(session_id)
        
        if expired_sessions:
            logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")