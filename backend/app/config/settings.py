# config/settings.py
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List, Optional
import os
from pathlib import Path

class Settings(BaseSettings):
    """Application settings and configuration"""
    
    # Application Info
    app_name: str = "DocTalk AI"
    app_version: str = "1.0.0"
    description: str = "Real-time GP Booking Voice Agent"
    
    # Server Configuration
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")
    debug: bool = Field(default=True, env="DEBUG")
    reload: bool = Field(default=True, env="RELOAD")
    
    # Security
    secret_key: str = Field(..., env="SECRET_KEY")
    algorithm: str = Field(default="HS256", env="ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # Database
    mongodb_connection_string: str = Field(..., env="MONGODB_CONNECTION_STRING")
    database_name: str = Field(default="doctalk_ai", env="DATABASE_NAME")
    
    # Redis (Optional)
    redis_url: Optional[str] = Field(default=None, env="REDIS_URL")
    cache_ttl: int = Field(default=300, env="CACHE_TTL")
    
    # API Keys
    deepgram_api_key: str = Field(..., env="DEEPGRAM_API_KEY")
    gemini_api_key: str = Field(..., env="GEMINI_API_KEY") 
    elevenlabs_api_key: str = Field(..., env="ELEVENLABS_API_KEY")
    
    # Voice Processing Settings
    deepgram_model: str = Field(default="nova-2", env="DEEPGRAM_MODEL")
    deepgram_language: str = Field(default="en-US", env="DEEPGRAM_LANGUAGE")
    elevenlabs_voice_id: str = Field(default="21m00Tcm4TlvDq8ikWAM", env="ELEVENLABS_VOICE_ID")
    elevenlabs_model: str = Field(default="eleven_turbo_v2", env="ELEVENLABS_MODEL")
    
    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        env="CORS_ORIGINS"
    )
    cors_credentials: bool = Field(default=True, env="CORS_CREDENTIALS")
    cors_methods: List[str] = Field(default=["*"], env="CORS_METHODS")
    cors_headers: List[str] = Field(default=["*"], env="CORS_HEADERS")
    
    # Rate Limiting
    rate_limit_requests: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(default=3600, env="RATE_LIMIT_WINDOW")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="logs/app.log", env="LOG_FILE")
    log_rotation: str = Field(default="1 day", env="LOG_ROTATION")
    log_retention: str = Field(default="30 days", env="LOG_RETENTION")
    
    # File Upload
    max_file_size: int = Field(default=10 * 1024 * 1024, env="MAX_FILE_SIZE")  # 10MB
    allowed_file_types: List[str] = Field(
        default=["audio/webm", "audio/wav", "audio/mp3", "audio/ogg"],
        env="ALLOWED_FILE_TYPES"
    )
    
    # WebSocket
    websocket_ping_interval: int = Field(default=20, env="WEBSOCKET_PING_INTERVAL")
    websocket_ping_timeout: int = Field(default=20, env="WEBSOCKET_PING_TIMEOUT")
    websocket_close_timeout: int = Field(default=10, env="WEBSOCKET_CLOSE_TIMEOUT")
    
    # Email Settings (Optional)
    smtp_host: Optional[str] = Field(default=None, env="SMTP_HOST")
    smtp_port: Optional[int] = Field(default=587, env="SMTP_PORT")
    smtp_user: Optional[str] = Field(default=None, env="SMTP_USER")
    smtp_password: Optional[str] = Field(default=None, env="SMTP_PASSWORD")
    from_email: Optional[str] = Field(default=None, env="FROM_EMAIL")
    
    # Webhook URLs (Optional)
    webhook_appointment_created: Optional[str] = Field(default=None, env="WEBHOOK_APPOINTMENT_CREATED")
    webhook_appointment_cancelled: Optional[str] = Field(default=None, env="WEBHOOK_APPOINTMENT_CANCELLED")
    
    # Analytics (Optional)
    google_analytics_id: Optional[str] = Field(default=None, env="GOOGLE_ANALYTICS_ID")
    sentry_dsn: Optional[str] = Field(default=None, env="SENTRY_DSN")
    
    # Voice Processing Limits
    max_audio_duration: int = Field(default=300, env="MAX_AUDIO_DURATION")  # 5 minutes
    max_transcript_length: int = Field(default=2000, env="MAX_TRANSCRIPT_LENGTH")
    voice_processing_timeout: int = Field(default=30, env="VOICE_PROCESSING_TIMEOUT")
    
    # Appointment Settings
    appointment_buffer_minutes: int = Field(default=15, env="APPOINTMENT_BUFFER_MINUTES")
    max_appointments_per_day: int = Field(default=50, env="MAX_APPOINTMENTS_PER_DAY")
    booking_advance_days: int = Field(default=90, env="BOOKING_ADVANCE_DAYS")
    
    # Doctor Settings
    default_consultation_duration: int = Field(default=30, env="DEFAULT_CONSULTATION_DURATION")
    working_hours_start: str = Field(default="09:00", env="WORKING_HOURS_START")
    working_hours_end: str = Field(default="17:00", env="WORKING_HOURS_END")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
        @classmethod
        def parse_env_var(cls, field_name: str, raw_val: str):
            if field_name in ['cors_origins', 'cors_methods', 'cors_headers', 'allowed_file_types']:
                return [x.strip() for x in raw_val.split(',')]
            return cls.json_loads(raw_val)
    
    @property
    def project_root(self) -> Path:
        """Get project root directory"""
        return Path(__file__).parent.parent.parent
    
    @property
    def log_dir(self) -> Path:
        """Get logs directory"""
        log_path = self.project_root / "logs"
        log_path.mkdir(exist_ok=True)
        return log_path
    
    def get_database_url(self) -> str:
        """Get formatted database URL"""
        return self.mongodb_connection_string
    
    def is_development(self) -> bool:
        """Check if running in development mode"""
        return self.debug
    
    def is_production(self) -> bool:
        """Check if running in production mode"""
        return not self.debug

# Global settings instance
settings = Settings()

# Validate required settings
def validate_settings():
    """Validate critical settings on startup"""
    required_fields = [
        'secret_key',
        'mongodb_connection_string',
        'deepgram_api_key',
        'gemini_api_key',
        'elevenlabs_api_key'
    ]
    
    missing_fields = []
    for field in required_fields:
        if not getattr(settings, field, None):
            missing_fields.append(field.upper())
    
    if missing_fields:
        raise ValueError(f"Missing required environment variables: {', '.join(missing_fields)}")
    
    # Create necessary directories
    settings.log_dir.mkdir(exist_ok=True)
    
    return True