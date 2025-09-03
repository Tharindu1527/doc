# models/appointment.py
from pydantic import BaseModel, Field, validator
from typing import Optional, Literal
from datetime import datetime, date, time
from enum import Enum

class AppointmentStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed" 
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"

class AppointmentType(str, Enum):
    CONSULTATION = "consultation"
    CHECKUP = "checkup"
    FOLLOWUP = "followup"
    EMERGENCY = "emergency"
    PROCEDURE = "procedure"

class AppointmentBase(BaseModel):
    """Base appointment model with common fields"""
    patient_name: str = Field(..., min_length=1, max_length=100)
    doctor: str = Field(..., min_length=1, max_length=100)
    date: str = Field(..., description="Appointment date in YYYY-MM-DD format")
    time: str = Field(..., description="Appointment time in HH:MM format")
    type: AppointmentType = AppointmentType.CONSULTATION
    notes: Optional[str] = Field(None, max_length=500)
    
    @validator('date')
    def validate_date(cls, v):
        """Validate date format and ensure it's not in the past"""
        try:
            appointment_date = datetime.strptime(v, "%Y-%m-%d").date()
            if appointment_date < date.today():
                raise ValueError("Appointment date cannot be in the past")
            return v
        except ValueError as e:
            if "does not match format" in str(e):
                raise ValueError("Date must be in YYYY-MM-DD format")
            raise e
    
    @validator('time')
    def validate_time(cls, v):
        """Validate time format"""
        try:
            datetime.strptime(v, "%H:%M")
            return v
        except ValueError:
            raise ValueError("Time must be in HH:MM format")

class AppointmentCreate(AppointmentBase):
    """Model for creating a new appointment"""
    patient_id: Optional[str] = Field(None, description="Existing patient ID")
    patient_phone: Optional[str] = Field(None, max_length=20)
    patient_email: Optional[str] = Field(None, max_length=100)
    
    @validator('patient_email')
    def validate_email(cls, v):
        """Basic email validation"""
        if v and '@' not in v:
            raise ValueError("Invalid email format")
        return v

class AppointmentUpdate(BaseModel):
    """Model for updating an appointment"""
    patient_name: Optional[str] = Field(None, min_length=1, max_length=100)
    doctor: Optional[str] = Field(None, min_length=1, max_length=100)
    date: Optional[str] = Field(None, description="Appointment date in YYYY-MM-DD format")
    time: Optional[str] = Field(None, description="Appointment time in HH:MM format")
    status: Optional[AppointmentStatus] = None
    type: Optional[AppointmentType] = None
    notes: Optional[str] = Field(None, max_length=500)
    
    @validator('date')
    def validate_date(cls, v):
        """Validate date format"""
        if v is None:
            return v
        try:
            appointment_date = datetime.strptime(v, "%Y-%m-%d").date()
            if appointment_date < date.today():
                raise ValueError("Appointment date cannot be in the past")
            return v
        except ValueError as e:
            if "does not match format" in str(e):
                raise ValueError("Date must be in YYYY-MM-DD format")
            raise e
    
    @validator('time')
    def validate_time(cls, v):
        """Validate time format"""
        if v is None:
            return v
        try:
            datetime.strptime(v, "%H:%M")
            return v
        except ValueError:
            raise ValueError("Time must be in HH:MM format")

class Appointment(AppointmentBase):
    """Complete appointment model with database fields"""
    id: str = Field(..., alias="_id")
    patient_id: Optional[str] = None
    status: AppointmentStatus = AppointmentStatus.PENDING
    created_at: datetime
    updated_at: datetime
    patient_phone: Optional[str] = None
    patient_email: Optional[str] = None
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class AppointmentResponse(BaseModel):
    """Response model for appointment operations"""
    success: bool
    message: str
    appointment: Optional[Appointment] = None
    error: Optional[str] = None

# Patient models
class PatientBase(BaseModel):
    """Base patient model"""
    name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., max_length=20)
    email: str = Field(..., max_length=100)
    date_of_birth: Optional[str] = Field(None, description="Date of birth in YYYY-MM-DD format")
    address: Optional[str] = Field(None, max_length=200)
    emergency_contact: Optional[str] = Field(None, max_length=100)
    emergency_phone: Optional[str] = Field(None, max_length=20)
    medical_notes: Optional[str] = Field(None, max_length=1000)
    
    @validator('email')
    def validate_email(cls, v):
        """Basic email validation"""
        if '@' not in v or '.' not in v:
            raise ValueError("Invalid email format")
        return v.lower()
    
    @validator('date_of_birth')
    def validate_dob(cls, v):
        """Validate date of birth"""
        if v is None:
            return v
        try:
            birth_date = datetime.strptime(v, "%Y-%m-%d").date()
            if birth_date > date.today():
                raise ValueError("Date of birth cannot be in the future")
            return v
        except ValueError as e:
            if "does not match format" in str(e):
                raise ValueError("Date of birth must be in YYYY-MM-DD format")
            raise e

class PatientCreate(PatientBase):
    """Model for creating a new patient"""
    pass

class Patient(PatientBase):
    """Complete patient model with database fields"""
    id: str = Field(..., alias="_id")
    created_at: datetime
    updated_at: datetime
    total_appointments: int = 0
    last_appointment: Optional[datetime] = None
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# Doctor models
class DoctorBase(BaseModel):
    """Base doctor model"""
    name: str = Field(..., min_length=1, max_length=100)
    specialty: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    license_number: Optional[str] = Field(None, max_length=50)
    years_of_experience: Optional[int] = Field(None, ge=0, le=100)
    consultation_fee: Optional[float] = Field(None, ge=0)
    available_days: Optional[list] = Field(default=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
    available_hours: Optional[dict] = Field(default={"start": "09:00", "end": "17:00"})
    
    @validator('email')
    def validate_email(cls, v):
        """Basic email validation"""
        if v and '@' not in v:
            raise ValueError("Invalid email format")
        return v.lower() if v else v

class DoctorCreate(DoctorBase):
    """Model for creating a new doctor"""
    pass

class Doctor(DoctorBase):
    """Complete doctor model with database fields"""
    id: str = Field(..., alias="_id")
    available: bool = True
    created_at: datetime
    updated_at: datetime
    total_appointments: int = 0
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# Voice interaction models
class VoiceRequest(BaseModel):
    """Model for voice processing requests"""
    audio_data: Optional[bytes] = None
    text: Optional[str] = None
    session_id: str
    user_id: Optional[str] = None
    context: Optional[dict] = None

class VoiceResponse(BaseModel):
    """Model for voice processing responses"""
    transcript: Optional[str] = None
    response_text: str
    audio_data: Optional[bytes] = None
    action_taken: Optional[str] = None
    appointment_result: Optional[dict] = None
    confidence: float = 0.0
    session_id: str

# Search and filter models
class AppointmentFilters(BaseModel):
    """Model for appointment filtering"""
    doctor: Optional[str] = None
    status: Optional[AppointmentStatus] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    patient_name: Optional[str] = None
    appointment_type: Optional[AppointmentType] = None
    
    @validator('date_from', 'date_to')
    def validate_dates(cls, v):
        """Validate date format"""
        if v is None:
            return v
        try:
            datetime.strptime(v, "%Y-%m-%d")
            return v
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")

class PaginationParams(BaseModel):
    """Model for pagination parameters"""
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=100)
    sort_by: Optional[str] = Field(default="date")
    sort_order: Literal["asc", "desc"] = "asc"