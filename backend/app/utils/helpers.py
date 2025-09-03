# utils/helpers.py
import re
import uuid
import hashlib
import secrets
import string
from datetime import datetime, date, time, timedelta
from typing import Dict, List, Any, Optional, Union
from email_validator import validate_email, EmailNotValidError
import phonenumbers
from phonenumbers import NumberParseException
import pytz

from ..config.settings import settings

# Date and Time Utilities
def get_current_timestamp() -> datetime:
    """Get current UTC timestamp"""
    return datetime.utcnow()

def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime to string"""
    return dt.strftime(format_str)

def parse_datetime(dt_str: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> datetime:
    """Parse datetime string"""
    return datetime.strptime(dt_str, format_str)

def get_date_range(start_date: Union[str, date], end_date: Union[str, date]) -> List[date]:
    """Get list of dates between start and end date"""
    if isinstance(start_date, str):
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
    if isinstance(end_date, str):
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
    
    dates = []
    current_date = start_date
    while current_date <= end_date:
        dates.append(current_date)
        current_date += timedelta(days=1)
    
    return dates

def is_business_day(check_date: Union[str, date]) -> bool:
    """Check if date is a business day (Monday-Friday)"""
    if isinstance(check_date, str):
        check_date = datetime.strptime(check_date, "%Y-%m-%d").date()
    
    return check_date.weekday() < 5  # 0-4 are Mon-Fri

def get_next_business_day(from_date: Union[str, date] = None) -> date:
    """Get next business day"""
    if from_date is None:
        from_date = date.today()
    elif isinstance(from_date, str):
        from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
    
    next_day = from_date + timedelta(days=1)
    while not is_business_day(next_day):
        next_day += timedelta(days=1)
    
    return next_day

def convert_timezone(dt: datetime, from_tz: str, to_tz: str) -> datetime:
    """Convert datetime between timezones"""
    from_timezone = pytz.timezone(from_tz)
    to_timezone = pytz.timezone(to_tz)
    
    # Localize if naive
    if dt.tzinfo is None:
        dt = from_timezone.localize(dt)
    
    return dt.astimezone(to_timezone)

# Validation Utilities
def validate_email_address(email: str) -> bool:
    """Validate email address format"""
    try:
        validate_email(email)
        return True
    except EmailNotValidError:
        return False

def validate_phone_number(phone: str, country: str = "US") -> Dict[str, Any]:
    """Validate and format phone number"""
    try:
        parsed_number = phonenumbers.parse(phone, country)
        
        return {
            "valid": phonenumbers.is_valid_number(parsed_number),
            "formatted": phonenumbers.format_number(parsed_number, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
            "national": phonenumbers.format_number(parsed_number, phonenumbers.PhoneNumberFormat.NATIONAL),
            "country_code": parsed_number.country_code,
            "national_number": parsed_number.national_number
        }
    except NumberParseException:
        return {
            "valid": False,
            "formatted": phone,
            "national": phone,
            "country_code": None,
            "national_number": None
        }

def validate_password_strength(password: str) -> Dict[str, Any]:
    """Validate password strength"""
    issues = []
    score = 0
    
    # Length check
    if len(password) >= 8:
        score += 1
    else:
        issues.append("Password must be at least 8 characters long")
    
    # Uppercase check
    if re.search(r'[A-Z]', password):
        score += 1
    else:
        issues.append("Password must contain at least one uppercase letter")
    
    # Lowercase check
    if re.search(r'[a-z]', password):
        score += 1
    else:
        issues.append("Password must contain at least one lowercase letter")
    
    # Digit check
    if re.search(r'\d', password):
        score += 1
    else:
        issues.append("Password must contain at least one digit")
    
    # Special character check
    if re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        score += 1
    else:
        issues.append("Password must contain at least one special character")
    
    strength_levels = {0: "Very Weak", 1: "Weak", 2: "Fair", 3: "Good", 4: "Strong", 5: "Very Strong"}
    
    return {
        "valid": len(issues) == 0,
        "score": score,
        "strength": strength_levels[score],
        "issues": issues
    }

# ID Generation
def generate_unique_id(prefix: str = "", length: int = 8) -> str:
    """Generate unique ID with optional prefix"""
    unique_part = uuid.uuid4().hex[:length].upper()
    return f"{prefix}{unique_part}" if prefix else unique_part

def generate_patient_id() -> str:
    """Generate unique patient ID"""
    return generate_unique_id("PAT-", 8)

def generate_doctor_id() -> str:
    """Generate unique doctor ID"""
    return generate_unique_id("DOC-", 8)

def generate_appointment_id() -> str:
    """Generate unique appointment ID"""
    return generate_unique_id("APT-", 10)

def generate_session_id() -> str:
    """Generate session ID"""
    return generate_unique_id("SES-", 12)

# Security Utilities
def hash_password(password: str) -> str:
    """Hash password using SHA-256 with salt"""
    salt = secrets.token_hex(16)
    password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return f"{salt}:{password_hash}"

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash"""
    try:
        salt, password_hash = hashed.split(':')
        return hashlib.sha256((password + salt).encode()).hexdigest() == password_hash
    except ValueError:
        return False

def generate_api_key() -> str:
    """Generate API key"""
    return secrets.token_urlsafe(32)

def generate_secure_token(length: int = 32) -> str:
    """Generate secure random token"""
    return secrets.token_urlsafe(length)

# Text Processing
def sanitize_string(text: str, max_length: int = None) -> str:
    """Sanitize string by removing dangerous characters"""
    if not text:
        return ""
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Remove script tags
    text = re.sub(r'<script.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove SQL injection patterns
    dangerous_patterns = [
        r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER)\b)',
        r'(--|;|\*|\/\*|\*\/)',
        r'(\b(OR|AND)\s+\d+\s*=\s*\d+)',
        r'(\bunion\b)',
    ]
    
    for pattern in dangerous_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    
    # Strip and limit length
    text = text.strip()
    if max_length and len(text) > max_length:
        text = text[:max_length]
    
    return text

def extract_keywords(text: str, min_length: int = 3) -> List[str]:
    """Extract keywords from text"""
    # Convert to lowercase and remove punctuation
    text = re.sub(r'[^\w\s]', ' ', text.lower())
    
    # Split into words
    words = text.split()
    
    # Filter words
    keywords = []
    stop_words = {
        'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
        'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
        'to', 'was', 'will', 'with', 'have', 'had', 'this', 'can', 'could',
        'should', 'would', 'but', 'or', 'not', 'what', 'when', 'where', 'who'
    }
    
    for word in words:
        if len(word) >= min_length and word not in stop_words:
            keywords.append(word)
    
    return list(set(keywords))  # Remove duplicates

# Data Processing
def paginate_results(data: List[Any], page: int = 1, per_page: int = 50) -> Dict[str, Any]:
    """Paginate list of results"""
    if page < 1:
        page = 1
    
    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    
    paginated_data = data[start_index:end_index]
    
    total_items = len(data)
    total_pages = (total_items + per_page - 1) // per_page
    
    return {
        "data": paginated_data,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_previous": page > 1,
            "has_next": page < total_pages,
            "previous_page": page - 1 if page > 1 else None,
            "next_page": page + 1 if page < total_pages else None
        }
    }

def filter_dict(data: Dict[str, Any], allowed_keys: List[str]) -> Dict[str, Any]:
    """Filter dictionary to only include allowed keys"""
    return {key: value for key, value in data.items() if key in allowed_keys}

def merge_dicts(*dicts: Dict[str, Any]) -> Dict[str, Any]:
    """Merge multiple dictionaries"""
    result = {}
    for d in dicts:
        result.update(d)
    return result

# File Utilities
def get_file_extension(filename: str) -> str:
    """Get file extension"""
    return filename.split('.')[-1].lower() if '.' in filename else ""

def is_allowed_file_type(filename: str, allowed_types: List[str]) -> bool:
    """Check if file type is allowed"""
    extension = get_file_extension(filename)
    return extension in [ext.lower() for ext in allowed_types]

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"

# API Response Helpers
def create_success_response(data: Any = None, message: str = "Success") -> Dict[str, Any]:
    """Create standardized success response"""
    response = {
        "success": True,
        "message": message,
        "timestamp": get_current_timestamp().isoformat()
    }
    
    if data is not None:
        response["data"] = data
    
    return response

def create_error_response(message: str, error_code: str = None, details: Any = None) -> Dict[str, Any]:
    """Create standardized error response"""
    response = {
        "success": False,
        "message": message,
        "timestamp": get_current_timestamp().isoformat()
    }
    
    if error_code:
        response["error_code"] = error_code
    
    if details:
        response["details"] = details
    
    return response

# Cache Key Generation
def generate_cache_key(*args: Any) -> str:
    """Generate cache key from arguments"""
    key_parts = []
    for arg in args:
        if isinstance(arg, (dict, list)):
            key_parts.append(str(hash(str(sorted(arg.items()) if isinstance(arg, dict) else arg))))
        else:
            key_parts.append(str(arg))
    
    return ":".join(key_parts)

# Health Check Utilities
def check_service_health(service_name: str, check_function) -> Dict[str, Any]:
    """Check service health"""
    start_time = datetime.utcnow()
    
    try:
        result = check_function()
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        return {
            "service": service_name,
            "status": "healthy",
            "response_time": duration,
            "details": result if isinstance(result, dict) else {"result": result}
        }
    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        return {
            "service": service_name,
            "status": "unhealthy",
            "response_time": duration,
            "error": str(e),
            "details": {"error_type": type(e).__name__}
        }

# Retry Mechanism
def retry_operation(func, max_retries: int = 3, delay: float = 1.0, backoff_factor: float = 2.0):
    """Retry operation with exponential backoff"""
    import time
    
    for attempt in range(max_retries + 1):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries:
                raise e
            
            wait_time = delay * (backoff_factor ** attempt)
            time.sleep(wait_time)

# Configuration Helpers
def get_environment() -> str:
    """Get current environment"""
    return "development" if settings.debug else "production"

def is_development() -> bool:
    """Check if running in development mode"""
    return settings.debug

def is_production() -> bool:
    """Check if running in production mode"""
    return not settings.debug