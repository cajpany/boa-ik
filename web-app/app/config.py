"""
Configuration settings for the AI Banking Web Application
"""
import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application
    APP_NAME: str = "AI Banking Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    SESSION_MAX_AGE: int = 3600  # 1 hour
    SESSION_WARNING_TIME: int = 300  # 5 minutes before expiry
    HTTPS_ONLY: bool = False  # Set to True in production
    ALLOWED_HOSTS: List[str] = ["*", "34.63.229.205", "localhost", "127.0.0.1"]
    CORS_ORIGINS: List[str] = ["*"]
    
    # Authentication
    MAX_LOGIN_ATTEMPTS: int = 5
    LOGIN_LOCKOUT_TIME: int = 300  # 5 minutes
    PASSWORD_MIN_LENGTH: int = 8
    REQUIRE_STRONG_PASSWORDS: bool = False  # For demo mode
    
    # Database
    DATABASE_URL: str = "sqlite:///./data/banking_app.db"  # SQLite with writable data directory
    DATABASE_ECHO: bool = False
    
    # External Services - Your existing endpoints
    MCP_SERVER_URL: str = "http://34.29.142.69"
    AI_AGENT_URL: str = "http://34.46.157.136"
    BANK_FRONTEND_URL: str = "http://34.44.90.53"
    
    # API Timeouts
    MCP_TIMEOUT: int = 30
    AI_TIMEOUT: int = 60
    
    # AI Configuration
    GEMINI_API_KEY: str = ""  # Set via environment variable
    AI_MODEL_NAME: str = "gemini-1.5-flash"
    AI_TEMPERATURE: float = 0.3
    AI_MAX_TOKENS: int = 8192
    
    # Background Jobs
    REDIS_URL: str = "redis://localhost:6379"  # For background tasks
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # Development settings
    RELOAD: bool = True
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Allow extra environment variables

# Create settings instance
settings = Settings()

# Environment-specific overrides
if os.getenv("ENVIRONMENT") == "production":
    settings.DEBUG = False
    settings.HTTPS_ONLY = False  # Force False for HTTP demo
    settings.DATABASE_ECHO = False
    settings.RELOAD = False
    settings.ALLOWED_HOSTS = ["your-domain.com", "localhost"]
    settings.CORS_ORIGINS = ["https://your-domain.com"]
elif os.getenv("ENVIRONMENT") == "development":
    settings.DEBUG = True
    settings.DATABASE_ECHO = True