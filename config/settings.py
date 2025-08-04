from pydantic_settings import BaseSettings
from typing import Optional, List
import os


class Settings(BaseSettings):
    """Application settings using Pydantic BaseSettings for environment variable handling"""
    
    # API Configuration
    app_name: str = "WMS Context API"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False
    
    # Qdrant Configuration
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection_name: str = "wms_documents"
    qdrant_timeout: int = 30
    
    # Embedding Configuration
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_cache_size: int = 1000
    max_embedding_length: int = 512
    
    # Search Configuration
    default_search_limit: int = 5
    min_similarity_score: float = 0.3
    max_similarity_score: float = 1.0
    
    # Workflow Configuration
    session_timeout_minutes: int = 60
    cleanup_interval_minutes: int = 15
    max_concurrent_sessions: int = 1000
    
    # Security Configuration
    cors_origins: List[str] = ["*"]
    cors_allow_credentials: bool = True
    cors_allow_methods: List[str] = ["*"]
    cors_allow_headers: List[str] = ["*"]
    
    # API Rate Limiting (if implemented)
    rate_limit_per_minute: int = 100
    rate_limit_burst: int = 20
    
    # Logging Configuration
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    log_file: Optional[str] = None
    
    # Health Check Configuration
    health_check_timeout: int = 5
    health_check_retries: int = 3
    
    # Response Configuration
    max_guidance_length: int = 1000
    max_next_steps: int = 5
    max_references: int = 10
    max_error_recovery_steps: int = 3
    
    # Document Processing Configuration
    max_document_size: int = 10485760  # 10MB in bytes
    allowed_document_types: List[str] = [
        "procedure", "guide", "faq", "troubleshooting", "reference", "policy"
    ]
    
    # Performance Configuration
    async_pool_size: int = 10
    connection_pool_size: int = 20
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
        # Environment variable prefixes
        env_prefix = ""
        
        # Field aliases for environment variables
        fields = {
            "qdrant_url": {"env": "QDRANT_URL"},
            "embedding_model": {"env": "EMBEDDING_MODEL"},
            "log_level": {"env": "LOG_LEVEL"},
            "debug": {"env": "DEBUG"},
            "cors_origins": {"env": "CORS_ORIGINS"},
        }
    
    def get_cors_origins(self) -> List[str]:
        """
        Get CORS origins, handling both string and list formats
        """
        if isinstance(self.cors_origins, str):
            # Handle comma-separated string from environment
            return [origin.strip() for origin in self.cors_origins.split(",")]
        return self.cors_origins
    
    def is_development(self) -> bool:
        """Check if running in development mode"""
        return self.debug or self.reload
    
    def is_production(self) -> bool:
        """Check if running in production mode"""
        return not self.is_development()
    
    def get_qdrant_config(self) -> dict:
        """Get Qdrant-specific configuration"""
        return {
            "url": self.qdrant_url,
            "timeout": self.qdrant_timeout,
            "collection_name": self.qdrant_collection_name,
        }
    
    def get_embedding_config(self) -> dict:
        """Get embedding-specific configuration"""
        return {
            "model_name": self.embedding_model,
            "cache_size": self.embedding_cache_size,
            "max_length": self.max_embedding_length,
        }
    
    def get_search_config(self) -> dict:
        """Get search-specific configuration"""
        return {
            "default_limit": self.default_search_limit,
            "min_score": self.min_similarity_score,
            "max_score": self.max_similarity_score,
        }
    
    def get_workflow_config(self) -> dict:
        """Get workflow-specific configuration"""
        return {
            "session_timeout_minutes": self.session_timeout_minutes,
            "cleanup_interval_minutes": self.cleanup_interval_minutes,
            "max_concurrent_sessions": self.max_concurrent_sessions,
        }
    
    def get_logging_config(self) -> dict:
        """Get logging configuration dictionary"""
        config = {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": self.log_format,
                },
                "detailed": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d - %(message)s",
                },
            },
            "handlers": {
                "default": {
                    "formatter": "default",
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {
                "level": self.log_level,
                "handlers": ["default"],
            },
            "loggers": {
                "uvicorn": {
                    "level": "INFO",
                    "handlers": ["default"],
                    "propagate": False,
                },
                "qdrant_client": {
                    "level": "WARNING",
                    "handlers": ["default"],
                    "propagate": False,
                },
            },
        }
        
        # Add file handler if log file is specified
        if self.log_file:
            config["handlers"]["file"] = {
                "formatter": "detailed",
                "class": "logging.FileHandler",
                "filename": self.log_file,
                "mode": "a",
            }
            config["root"]["handlers"].append("file")
        
        return config
    
    def validate_settings(self) -> List[str]:
        """
        Validate settings and return list of issues found
        """
        issues = []
        
        # Validate Qdrant URL
        if not self.qdrant_url or not self.qdrant_url.startswith(("http://", "https://")):
            issues.append("Invalid Qdrant URL format")
        
        # Validate ports
        if not (1 <= self.port <= 65535):
            issues.append("Port must be between 1 and 65535")
        
        # Validate timeouts
        if self.session_timeout_minutes <= 0:
            issues.append("Session timeout must be positive")
        
        if self.qdrant_timeout <= 0:
            issues.append("Qdrant timeout must be positive")
        
        # Validate search parameters
        if not (0.0 <= self.min_similarity_score <= 1.0):
            issues.append("Minimum similarity score must be between 0.0 and 1.0")
        
        if not (0.0 <= self.max_similarity_score <= 1.0):
            issues.append("Maximum similarity score must be between 0.0 and 1.0")
        
        if self.min_similarity_score > self.max_similarity_score:
            issues.append("Minimum similarity score cannot be greater than maximum")
        
        # Validate limits
        if self.default_search_limit <= 0:
            issues.append("Default search limit must be positive")
        
        if self.max_concurrent_sessions <= 0:
            issues.append("Maximum concurrent sessions must be positive")
        
        return issues


# Global settings instance
settings = Settings()

# Validate settings on import
validation_issues = settings.validate_settings()
if validation_issues:
    import warnings
    for issue in validation_issues:
        warnings.warn(f"Settings validation issue: {issue}")

# Export commonly used configurations
QDRANT_CONFIG = settings.get_qdrant_config()
EMBEDDING_CONFIG = settings.get_embedding_config()
SEARCH_CONFIG = settings.get_search_config()
WORKFLOW_CONFIG = settings.get_workflow_config()
LOGGING_CONFIG = settings.get_logging_config()