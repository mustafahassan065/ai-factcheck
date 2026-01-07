import os
from typing import List, Optional
from pydantic import BaseSettings, Field, validator
from functools import lru_cache
import logging

logger = logging.getLogger(__name__)

class Settings(BaseSettings):
    # App Configuration
    app_name: str = Field(default="AI FactCheck", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    debug: bool = Field(default=True, description="Debug mode")
    environment: str = Field(default="development", description="Environment (development/production)")
    
    # Server Configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    api_v1_prefix: str = Field(default="/api/v1", description="API prefix")
    
    # Database Configuration
    database_url: str = Field(default="sqlite:///./app.db", description="Database connection URL")
    
    # Security Configuration
    secret_key: str = Field(default="your-secret-key-change-in-production-12345", 
                           description="JWT secret key")
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30, description="Token expiration minutes")
    
    # ========== API KEYS SECTION ==========
    
    # Google FactCheck API
    google_factcheck_api_key: Optional[str] = Field(
        default=None, 
        description="Google FactCheck Tools API Key"
    )
    
    # Alternative environment variable name (for compatibility)
    
    
    # Google Custom Search API (optional)
    google_search_api_key: Optional[str] = Field(
        default=None,
        description="Google Custom Search API Key"
    )
    
    # Google Search Engine ID (optional)
    google_search_engine_id: Optional[str] = Field(
        default=None,
        description="Google Custom Search Engine ID"
    )
    
    # NewsAPI
    newsapi_key: Optional[str] = Field(
        default=None,
        description="NewsAPI.org API Key"
    )
    
    # OpenAI API (optional for advanced NLP)
    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API Key for GPT-based verification"
    )
    
    # SerpAPI (optional for web search)
    serpapi_key: Optional[str] = Field(
        default=None,
        description="SerpAPI Key for web search"
    )
    
    # ========== API ENDPOINTS SECTION ==========
    
    # Google FactCheck API Endpoint
    google_factcheck_api_url: str = Field(
        default="https://factchecktools.googleapis.com/v1alpha1",
        description="Google FactCheck API base URL"
    )
    
    # NewsAPI Endpoint
    newsapi_url: str = Field(
        default="https://newsapi.org/v2",
        description="NewsAPI base URL"
    )
    
    # Wikipedia API
    wikipedia_api_endpoint: str = Field(
        default="https://en.wikipedia.org/api/rest_v1",
        description="Wikipedia REST API endpoint"
    )
    
    # FactCheck.org RSS
    factcheck_org_rss: str = Field(
        default="https://www.factcheck.org/feed/",
        description="FactCheck.org RSS feed URL"
    )
    
    # Media Bias FactCheck API
    mediabiasfactcheck_api: str = Field(
        default="https://mediabiasfactcheck.com/api/",
        description="Media Bias FactCheck API URL"
    )
    gnews_api_key: str | None = Field(default=None, env="GNEWS_API_KEY")


    # ========== APPLICATION SETTINGS SECTION ==========
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(
        default=60,
        description="Requests per minute limit"
    )
    
    # Upload Limits
    max_upload_size: int = Field(
        default=5242880,  # 5MB
        description="Maximum file upload size in bytes"
    )
    
    # NLP Settings
    default_nlp_model: str = Field(
        default="en_core_web_sm",
        description="Default spaCy NLP model"
    )
    
    similarity_threshold: float = Field(
        default=0.85,
        description="Similarity threshold for claim matching",
        ge=0.0,
        le=1.0
    )
    
    max_claims_per_article: int = Field(
        default=10,
        description="Maximum claims to extract per article"
    )
    
    # Cache Settings
    cache_ttl_minutes: int = Field(
        default=60,
        description="Cache time-to-live in minutes"
    )
    
    max_cache_size: int = Field(
        default=1000,
        description="Maximum cache size in items"
    )
    
    # News Freshness
    news_freshness_hours: int = Field(
        default=24,
        description="News articles freshness threshold in hours"
    )
    
    # File Upload
    allowed_file_types: List[str] = Field(
        default=["text/plain", "text/html", "application/json"],
        description="Allowed file types for upload"
    )
    
    # CORS Settings
    cors_origins: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://localhost:5173",
            "http://localhost:8000",
        ],
        description="Allowed CORS origins"
    )
    
    # ========== VALIDATORS ==========
    
    @validator("google_factcheck_api_key", pre=True)
    def load_google_factcheck_key(cls, v):
      if v:
        return v
      return os.getenv("GOOGLE_FACTCHECK_API_KEY")

    
    @validator('newsapi_key', pre=True, always=True)
    def validate_newsapi_key(cls, v):
        """Validate NewsAPI key"""
        if v:
            logger.info(f"✅ NewsAPI key loaded: {v[:10]}...")
            return v
        
        # Check environment variable
        env_key = os.getenv('NEWSAPI_KEY')
        if env_key:
            logger.info(f"✅ NewsAPI key loaded from environment: {env_key[:10]}...")
            return env_key
        
        logger.warning("⚠️ NewsAPI key not found. News verification will be limited.")
        return None
    
    @validator('gnews_api_key', pre=True, always=True)
    def validate_gnews_api_key(cls, v):
     if v:
        logger.info(f"✅ GNews API key loaded: {v[:10]}...")
        return v

     env_key = os.getenv("GNEWS_API_KEY")
     if env_key:
        logger.info(f"✅ GNews API key loaded from environment: {env_key[:10]}...")
        return env_key

     logger.warning("⚠️ GNews API key not found. GNews verification will be disabled.")
     return None

    
    @validator('openai_api_key', pre=True, always=True)
    def validate_openai_api_key(cls, v):
        """Validate OpenAI API key"""
        if v:
            logger.info(f"✅ OpenAI API key loaded: {v[:10]}...")
            return v
        
        env_key = os.getenv('OPENAI_API_KEY')
        if env_key:
            logger.info(f"✅ OpenAI API key loaded from environment: {env_key[:10]}...")
            return env_key
        
        logger.info("ℹ️ OpenAI API key not found. GPT-based verification will be disabled.")
        return None
    
    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'
        case_sensitive = False  # Allow both uppercase and lowercase
        extra = 'ignore'  # Ignore extra fields in .env file
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._log_initialization()
    
    def _log_initialization(self):
        """Log initialization details"""
        logger.info(f"🚀 Initializing {self.app_name} v{self.app_version}")
        logger.info(f"📁 Environment: {self.environment}")
        logger.info(f"🔧 Debug mode: {self.debug}")
        
        # Log API availability
        logger.info("🔑 API Key Status:")
        logger.info(f"  Google FactCheck: {'✅ Available' if self.google_factcheck_api_key else '❌ Not available'}")
        logger.info(f"  NewsAPI: {'✅ Available' if self.newsapi_key else '❌ Not available'}")
        logger.info(f"  OpenAI: {'✅ Available' if self.openai_api_key else '❌ Not available'}")
        logger.info(f"  Wikipedia: ✅ Available (no API key required)")
        logger.info(f"  GNews: {'✅ Available' if self.gnews_api_key else '❌ Not available'}")

        
        # Log configuration summary
        logger.info("⚙️ Configuration Summary:")
        logger.info(f"  Database: {self.database_url}")
        logger.info(f"  CORS Origins: {len(self.cors_origins)} allowed")
        logger.info(f"  Max Claims per Article: {self.max_claims_per_article}")
        logger.info(f"  Similarity Threshold: {self.similarity_threshold}")
        logger.info(f"  Cache TTL: {self.cache_ttl_minutes} minutes")
    
    def is_google_factcheck_available(self) -> bool:
     return bool(self.google_factcheck_api_key)

    
    def is_newsapi_available(self) -> bool:
        """Check if NewsAPI is available"""
        return bool(self.newsapi_key and len(self.newsapi_key) > 10)
    
    def is_openai_available(self) -> bool:
        """Check if OpenAI API is available"""
        return bool(self.openai_api_key and len(self.openai_api_key) > 20)
    
    def get_all_available_apis(self) -> List[str]:
        """Get list of all available APIs"""
        available_apis = ["Wikipedia"]
        
        if self.is_google_factcheck_available():
            available_apis.append("Google FactCheck")
        
        if self.is_newsapi_available():
            available_apis.append("NewsAPI")
        
        if self.is_openai_available():
            available_apis.append("OpenAI")
        
        return available_apis

@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    
    Returns:
        Settings: Application settings instance
    """
    settings = Settings()
    
    # Debug: Print all loaded settings (without sensitive values)
    if settings.debug:
        print("\n" + "="*60)
        print("🔧 SETTINGS LOADED SUCCESSFULLY")
        print("="*60)
        print(f"App: {settings.app_name} v{settings.app_version}")
        print(f"Environment: {settings.environment}")
        print(f"Server: http://{settings.host}:{settings.port}")
        print("\n📡 API AVAILABILITY:")
        print(f"  • Wikipedia: ✅ Ready")
        print(f"  • Google FactCheck: {'✅ Ready' if settings.is_google_factcheck_available() else '❌ Not available'}")
        print(f"  • NewsAPI: {'✅ Ready' if settings.is_newsapi_available() else '❌ Not available'}")
        print(f"  • OpenAI: {'✅ Ready' if settings.is_openai_available() else '❌ Not available'}")
        print(f"  GNews: {'✅ Available' if settings.gnews_api_key else '❌ Not available'}")
        print("\n⚙️ CONFIGURATION:")
        print(f"  • Database: {settings.database_url}")
        print(f"  • CORS Origins: {len(settings.cors_origins)} allowed")
        print(f"  • Max Upload Size: {settings.max_upload_size/1024/1024:.1f} MB")
        print(f"  • Cache TTL: {settings.cache_ttl_minutes} minutes")
        print("="*60 + "\n")
    
    return settings

# Helper function to get API status
def get_api_status() -> dict:
    """
    Get detailed API status for health check
    
    Returns:
        dict: API status information
    """
    settings = get_settings()
    
    return {
        "wikipedia": {
            "available": True,
            "requires_key": False,
            "status": "active"
        },
        "google_factcheck": {
            "available": settings.is_google_factcheck_available(),
            "requires_key": True,
            "status": "active" if settings.is_google_factcheck_available() else "inactive",
            "key_present": bool(settings.google_factcheck_api_key)
        },
        "newsapi": {
            "available": settings.is_newsapi_available(),
            "requires_key": True,
            "status": "active" if settings.is_newsapi_available() else "inactive",
            "key_present": bool(settings.newsapi_key)
        },
        "openai": {
            "available": settings.is_openai_available(),
            "requires_key": True,
            "status": "active" if settings.is_openai_available() else "inactive",
            "key_present": bool(settings.openai_api_key)
        }
    }

# Quick test to verify settings loading
if __name__ == "__main__":
    print("Testing settings loading...")
    try:
        settings = get_settings()
        print(f"✅ Settings loaded successfully for {settings.app_name}")
        
        print("\nAPI Status:")
        api_status = get_api_status()
        for api, status in api_status.items():
            print(f"  {api}: {'✅' if status['available'] else '❌'} {status['status']}")
            
    except Exception as e:
        print(f"❌ Error loading settings: {e}")