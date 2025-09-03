# models/doctor.py
from pydantic import BaseModel, Field, validator, EmailStr
from typing import Optional, List, Dict
from datetime import datetime, date, time
from enum import Enum

class DoctorStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    RETIRED = "retired"

class Specialty(str, Enum):
    GENERAL_MEDICINE = "general_medicine"
    CARDIOLOGY = "cardiology"
    DERMATOLOGY = "dermatology"
    ENDOCRINOLOGY = "endocrinology"
    GASTROENTEROLOGY = "gastroenterology"
    NEUROLOGY = "neurology"
    ONCOLOGY = "oncology"
    ORTHOPEDICS = "orthopedics"
    PEDIATRICS = "pediatrics"
    PSYCHIATRY = "psychiatry"
    PULMONOLOGY = "pulmonology"
    RADIOLOGY = "radiology"
    UROLOGY = "urology"
    OBSTETRICS_GYNECOLOGY = "obstetrics_gynecology"
    OPHTHALMOLOGY = "ophthalmology"
    OTOLARYNGOLOGY = "otolaryngology"
    ANESTHESIOLOGY = "anesthesiology"
    EMERGENCY_MEDICINE = "emergency_medicine"
    FAMILY_MEDICINE = "family_medicine"
    INTERNAL_MEDICINE = "internal_medicine"

class DoctorTitle(str, Enum):
    DR = "Dr."
    PROF_DR = "Prof. Dr."
    MD = "MD"
    DO = "DO"
    NP = "NP"  # Nurse Practitioner
    PA = "PA"  # Physician Assistant

class WeekDay(str, Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"

class WorkingHours(BaseModel):
    """Working hours for a specific day"""
    day: WeekDay
    start_time: time
    end_time: time
    is_working: bool = True
    break_start: Optional[time] = None
    break_end: Optional[time] = None
    
    @validator('end_time')
    def validate_end_time(cls, v, values):
        if 'start_time' in values and values['start_time']:
            if v <= values['start_time']:
                raise ValueError("End time must be after start time")
        return v
    
    @validator('break_end')
    def validate_break_times(cls, v, values):
        if v and 'break_start' in values and values['break_start']:
            if v <= values['break_start']:
                raise ValueError("Break end time must be after break start time")
            
            # Ensure break is within working hours
            if 'start_time' in values and 'end_time' in values:
                start = values['start_time']
                end = values['end_time']
                break_start = values['break_start']
                
                if break_start < start or break_start > end:
                    raise ValueError("Break must be within working hours")
                if v < start or v > end:
                    raise ValueError("Break must be within working hours")
        
        return v

class Education(BaseModel):
    """Doctor's education information"""
    degree: str = Field(..., min_length=1, max_length=100)
    institution: str = Field(..., min_length=1, max_length=200)
    graduation_year: int = Field(..., ge=1900, le=2030)
    country: str = Field(default="United States", max_length=100)

class License(BaseModel):
    """Medical license information"""
    license_number: str = Field(..., min_length=1, max_length=50)
    issuing_state: str = Field(..., min_length=2, max_length=50)
    issue_date: date
    expiry_date: date
    status: str = Field(default="active")
    
    @validator('expiry_date')
    def validate_expiry_date(cls, v, values):
        if 'issue_date' in values and values['issue_date']:
            if v <= values['issue_date']:
                raise ValueError("Expiry date must be after issue date")
        return v
    
    @validator('expiry_date')
    def validate_not_expired(cls, v):
        if v < date.today():
            raise ValueError("License is expired")
        return v

class Certification(BaseModel):
    """Board certification information"""
    board_name: str = Field(..., min_length=1, max_length=200)
    certification_name: str = Field(..., min_length=1, max_length=200)
    certification_date: date
    expiry_date: Optional[date] = None
    certification_number: Optional[str] = Field(None, max_length=50)

class Language(BaseModel):
    """Language proficiency"""
    language: str = Field(..., min_length=1, max_length=50)
    proficiency: str = Field(default="fluent")  # basic, intermediate, fluent, native

class ServiceOffered(BaseModel):
    """Services offered by the doctor"""
    service_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    duration_minutes: int = Field(default=30, ge=15, le=240)
    price: Optional[float] = Field(None, ge=0)

class DoctorBase(BaseModel):
    """Base doctor model with essential information"""
    # Personal Information
    title: DoctorTitle = DoctorTitle.DR
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    
    # Contact Information
    phone: str = Field(..., max_length=20)
    email: EmailStr
    office_address: str = Field(..., min_length=1, max_length=200)
    office_city: str = Field(..., min_length=1, max_length=50)
    office_state: str = Field(..., min_length=2, max_length=50)
    office_zip_code: str = Field(..., min_length=5, max_length=10)
    
    # Professional Information
    primary_specialty: Specialty
    subspecialties: List[Specialty] = Field(default_factory=list)
    years_of_experience: int = Field(..., ge=0, le=70)
    
    # Education and Credentials
    education: List[Education] = Field(default_factory=list)
    licenses: List[License] = Field(default_factory=list)
    certifications: List[Certification] = Field(default_factory=list)
    
    # Practice Information
    hospital_affiliations: List[str] = Field(default_factory=list)
    consultation_fee: Optional[float] = Field(None, ge=0)
    services_offered: List[ServiceOffered] = Field(default_factory=list)
    
    # Working Schedule
    working_hours: List[WorkingHours] = Field(default_factory=list)
    
    # Languages
    languages_spoken: List[Language] = Field(default_factory=list)
    
    # Additional Information
    biography: Optional[str] = Field(None, max_length=2000)
    research_interests: Optional[str] = Field(None, max_length=1000)
    awards_and_recognitions: List[str] = Field(default_factory=list)
    publications: List[str] = Field(default_factory=list)
    
    @validator('phone')
    def validate_phone(cls, v):
        """Basic phone validation"""
        digits = ''.join(filter(str.isdigit, v))
        if len(digits) < 10:
            raise ValueError("Phone number must have at least 10 digits")
        return v
    
    @validator('office_zip_code')
    def validate_zip_code(cls, v):
        """Validate ZIP code format"""
        clean_zip = v.replace(' ', '').replace('-', '')
        if not clean_zip.isdigit() or len(clean_zip) not in [5, 9]:
            raise ValueError("ZIP code must be 5 or 9 digits")
        return v
    
    @validator('licenses')
    def validate_licenses(cls, v):
        """Ensure at least one valid license"""
        if not v or len(v) == 0:
            raise ValueError("At least one medical license is required")
        return v
    
    @property
    def full_name(self) -> str:
        """Get doctor's full name with title"""
        return f"{self.title} {self.first_name} {self.last_name}"
    
    @property
    def display_name(self) -> str:
        """Get doctor's display name"""
        return f"{self.title} {self.last_name}"
    
    @property
    def all_specialties(self) -> List[Specialty]:
        """Get all specialties including primary and subspecialties"""
        return [self.primary_specialty] + self.subspecialties

class DoctorCreate(DoctorBase):
    """Model for creating a new doctor"""
    pass

class DoctorUpdate(BaseModel):
    """Model for updating doctor information"""
    # Allow partial updates of any field
    title: Optional[DoctorTitle] = None
    first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    office_address: Optional[str] = Field(None, min_length=1, max_length=200)
    office_city: Optional[str] = Field(None, min_length=1, max_length=50)
    office_state: Optional[str] = Field(None, min_length=2, max_length=50)
    office_zip_code: Optional[str] = Field(None, min_length=5, max_length=10)
    primary_specialty: Optional[Specialty] = None
    subspecialties: Optional[List[Specialty]] = None
    years_of_experience: Optional[int] = Field(None, ge=0, le=70)
    education: Optional[List[Education]] = None
    licenses: Optional[List[License]] = None
    certifications: Optional[List[Certification]] = None
    hospital_affiliations: Optional[List[str]] = None
    consultation_fee: Optional[float] = Field(None, ge=0)
    services_offered: Optional[List[ServiceOffered]] = None
    working_hours: Optional[List[WorkingHours]] = None
    languages_spoken: Optional[List[Language]] = None
    biography: Optional[str] = Field(None, max_length=2000)
    research_interests: Optional[str] = Field(None, max_length=1000)
    awards_and_recognitions: Optional[List[str]] = None
    publications: Optional[List[str]] = None

class Doctor(DoctorBase):
    """Complete doctor model with database fields"""
    id: str = Field(..., alias="_id")
    doctor_id: str = Field(..., description="Unique doctor identifier")
    status: DoctorStatus = DoctorStatus.ACTIVE
    available: bool = Field(default=True)
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # Statistics
    total_appointments: int = Field(default=0, ge=0)
    total_patients: int = Field(default=0, ge=0)
    average_rating: Optional[float] = Field(None, ge=0, le=5)
    total_reviews: int = Field(default=0, ge=0)
    
    # Schedule Information
    next_available_slot: Optional[datetime] = None
    current_load: int = Field(default=0, ge=0, description="Current number of appointments today")
    max_daily_appointments: int = Field(default=20, ge=1, le=50)
    
    # Preferences
    appointment_buffer_minutes: int = Field(default=15, ge=0, le=60)
    auto_confirm_appointments: bool = Field(default=False)
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat(),
            time: lambda v: v.isoformat()
        }
        schema_extra = {
            "example": {
                "title": "Dr.",
                "first_name": "John",
                "last_name": "Smith",
                "phone": "+1234567890",
                "email": "dr.smith@clinic.com",
                "office_address": "123 Medical Center Dr",
                "office_city": "Anytown",
                "office_state": "CA",
                "office_zip_code": "12345",
                "primary_specialty": "general_medicine",
                "years_of_experience": 15,
                "consultation_fee": 200.0,
                "education": [
                    {
                        "degree": "MD",
                        "institution": "Harvard Medical School",
                        "graduation_year": 2005
                    }
                ],
                "licenses": [
                    {
                        "license_number": "MD123456",
                        "issuing_state": "CA",
                        "issue_date": "2005-06-01",
                        "expiry_date": "2025-06-01"
                    }
                ],
                "working_hours": [
                    {
                        "day": "monday",
                        "start_time": "09:00:00",
                        "end_time": "17:00:00",
                        "is_working": True
                    }
                ],
                "languages_spoken": [
                    {
                        "language": "English",
                        "proficiency": "native"
                    }
                ]
            }
        }

class DoctorResponse(BaseModel):
    """Response model for doctor operations"""
    success: bool
    message: str
    doctor: Optional[Doctor] = None
    error: Optional[str] = None

class DoctorAvailability(BaseModel):
    """Doctor availability information"""
    doctor_id: str
    date: date
    available_slots: List[str] = Field(default_factory=list)
    booked_slots: List[str] = Field(default_factory=list)
    working_hours: Optional[WorkingHours] = None
    is_working_day: bool = True

class DoctorSearchFilters(BaseModel):
    """Model for doctor search and filtering"""
    name: Optional[str] = None
    specialty: Optional[Specialty] = None
    city: Optional[str] = None
    state: Optional[str] = None
    available: Optional[bool] = None
    status: Optional[DoctorStatus] = None
    min_experience: Optional[int] = Field(None, ge=0)
    max_consultation_fee: Optional[float] = Field(None, ge=0)
    languages: Optional[List[str]] = None
    hospital_affiliation: Optional[str] = None
    
    @validator('min_experience')
    def validate_experience(cls, v):
        if v and v > 50:
            raise ValueError("Minimum experience cannot exceed 50 years")
        return v

class DoctorStats(BaseModel):
    """Doctor statistics model"""
    total_appointments_today: int = 0
    total_appointments_week: int = 0
    total_appointments_month: int = 0
    average_appointment_duration: float = 0.0
    patient_satisfaction_score: Optional[float] = None
    cancellation_rate: float = 0.0
    no_show_rate: float = 0.0
    upcoming_appointments: int = 0