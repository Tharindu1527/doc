# models/patient.py
from pydantic import BaseModel, Field, validator, EmailStr
from typing import Optional, List, Dict
from datetime import datetime, date
from enum import Enum

class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"

class BloodType(str, Enum):
    A_POSITIVE = "A+"
    A_NEGATIVE = "A-"
    B_POSITIVE = "B+"
    B_NEGATIVE = "B-"
    AB_POSITIVE = "AB+"
    AB_NEGATIVE = "AB-"
    O_POSITIVE = "O+"
    O_NEGATIVE = "O-"
    UNKNOWN = "unknown"

class InsuranceProvider(str, Enum):
    AETNA = "aetna"
    BLUE_CROSS = "blue_cross"
    CIGNA = "cigna"
    HUMANA = "humana"
    KAISER = "kaiser"
    MEDICAID = "medicaid"
    MEDICARE = "medicare"
    UNITED_HEALTH = "united_health"
    OTHER = "other"
    SELF_PAY = "self_pay"

class PatientStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DECEASED = "deceased"
    TRANSFERRED = "transferred"

class EmergencyContact(BaseModel):
    """Emergency contact information"""
    name: str = Field(..., min_length=1, max_length=100)
    relationship: str = Field(..., min_length=1, max_length=50)
    phone: str = Field(..., max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=200)
    is_primary: bool = Field(default=True)

class Insurance(BaseModel):
    """Insurance information"""
    provider: InsuranceProvider
    policy_number: str = Field(..., min_length=1, max_length=50)
    group_number: Optional[str] = Field(None, max_length=50)
    subscriber_name: Optional[str] = Field(None, max_length=100)
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    copay_amount: Optional[float] = Field(None, ge=0)
    
    @validator('expiry_date')
    def validate_expiry_date(cls, v, values):
        if v and 'effective_date' in values and values['effective_date']:
            if v <= values['effective_date']:
                raise ValueError("Expiry date must be after effective date")
        return v

class MedicalHistory(BaseModel):
    """Medical history entry"""
    condition: str = Field(..., min_length=1, max_length=100)
    diagnosis_date: Optional[date] = None
    status: str = Field(default="active")  # active, resolved, chronic
    notes: Optional[str] = Field(None, max_length=500)
    treating_doctor: Optional[str] = Field(None, max_length=100)

class Allergy(BaseModel):
    """Allergy information"""
    allergen: str = Field(..., min_length=1, max_length=100)
    reaction: str = Field(..., min_length=1, max_length=200)
    severity: str = Field(default="mild")  # mild, moderate, severe
    notes: Optional[str] = Field(None, max_length=300)
    discovered_date: Optional[date] = None

class Medication(BaseModel):
    """Current medication"""
    name: str = Field(..., min_length=1, max_length=100)
    dosage: str = Field(..., min_length=1, max_length=50)
    frequency: str = Field(..., min_length=1, max_length=50)
    prescribed_by: Optional[str] = Field(None, max_length=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=300)

class PatientBase(BaseModel):
    """Base patient model with essential information"""
    # Personal Information
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    date_of_birth: date
    gender: Gender
    
    # Contact Information
    phone: str = Field(..., max_length=20)
    email: EmailStr
    address: str = Field(..., min_length=1, max_length=200)
    city: str = Field(..., min_length=1, max_length=50)
    state: str = Field(..., min_length=2, max_length=50)
    zip_code: str = Field(..., min_length=5, max_length=10)
    country: str = Field(default="United States", max_length=50)
    
    # Medical Information
    blood_type: BloodType = BloodType.UNKNOWN
    height: Optional[float] = Field(None, ge=0, le=300, description="Height in cm")
    weight: Optional[float] = Field(None, ge=0, le=1000, description="Weight in kg")
    
    # Emergency Contact
    emergency_contacts: List[EmergencyContact] = Field(default_factory=list)
    
    # Insurance
    insurance: Optional[Insurance] = None
    
    # Medical History
    medical_history: List[MedicalHistory] = Field(default_factory=list)
    allergies: List[Allergy] = Field(default_factory=list)
    current_medications: List[Medication] = Field(default_factory=list)
    
    # Additional Information
    preferred_language: str = Field(default="English", max_length=50)
    occupation: Optional[str] = Field(None, max_length=100)
    marital_status: Optional[str] = Field(None, max_length=20)
    notes: Optional[str] = Field(None, max_length=1000)
    
    @validator('date_of_birth')
    def validate_date_of_birth(cls, v):
        """Validate date of birth is not in the future and reasonable"""
        if v > date.today():
            raise ValueError("Date of birth cannot be in the future")
        
        # Check if age is reasonable (0-150 years)
        age = (date.today() - v).days // 365
        if age > 150:
            raise ValueError("Age cannot be more than 150 years")
        
        return v
    
    @validator('phone')
    def validate_phone(cls, v):
        """Basic phone validation"""
        # Remove spaces and special characters for validation
        digits = ''.join(filter(str.isdigit, v))
        if len(digits) < 10:
            raise ValueError("Phone number must have at least 10 digits")
        return v
    
    @validator('zip_code')
    def validate_zip_code(cls, v):
        """Validate ZIP code format"""
        # Remove spaces and hyphens
        clean_zip = v.replace(' ', '').replace('-', '')
        if not clean_zip.isdigit() or len(clean_zip) not in [5, 9]:
            raise ValueError("ZIP code must be 5 or 9 digits")
        return v
    
    @validator('emergency_contacts')
    def validate_emergency_contacts(cls, v):
        """Ensure at least one emergency contact"""
        if not v or len(v) == 0:
            raise ValueError("At least one emergency contact is required")
        
        # Ensure only one primary contact
        primary_contacts = [contact for contact in v if contact.is_primary]
        if len(primary_contacts) != 1:
            raise ValueError("Exactly one emergency contact must be marked as primary")
        
        return v
    
    @property
    def full_name(self) -> str:
        """Get patient's full name"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self) -> int:
        """Calculate patient's age"""
        return (date.today() - self.date_of_birth).days // 365
    
    @property
    def primary_emergency_contact(self) -> Optional[EmergencyContact]:
        """Get primary emergency contact"""
        for contact in self.emergency_contacts:
            if contact.is_primary:
                return contact
        return None

class PatientCreate(PatientBase):
    """Model for creating a new patient"""
    pass

class PatientUpdate(BaseModel):
    """Model for updating patient information"""
    # Allow partial updates of any field
    first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, min_length=1, max_length=200)
    city: Optional[str] = Field(None, min_length=1, max_length=50)
    state: Optional[str] = Field(None, min_length=2, max_length=50)
    zip_code: Optional[str] = Field(None, min_length=5, max_length=10)
    country: Optional[str] = Field(None, max_length=50)
    blood_type: Optional[BloodType] = None
    height: Optional[float] = Field(None, ge=0, le=300)
    weight: Optional[float] = Field(None, ge=0, le=1000)
    emergency_contacts: Optional[List[EmergencyContact]] = None
    insurance: Optional[Insurance] = None
    medical_history: Optional[List[MedicalHistory]] = None
    allergies: Optional[List[Allergy]] = None
    current_medications: Optional[List[Medication]] = None
    preferred_language: Optional[str] = Field(None, max_length=50)
    occupation: Optional[str] = Field(None, max_length=100)
    marital_status: Optional[str] = Field(None, max_length=20)
    notes: Optional[str] = Field(None, max_length=1000)

class Patient(PatientBase):
    """Complete patient model with database fields"""
    id: str = Field(..., alias="_id")
    patient_id: str = Field(..., description="Unique patient identifier")
    status: PatientStatus = PatientStatus.ACTIVE
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # Statistics
    total_appointments: int = Field(default=0, ge=0)
    last_appointment_date: Optional[datetime] = None
    next_appointment_date: Optional[datetime] = None
    
    # Preferences
    preferred_doctor: Optional[str] = None
    preferred_appointment_time: Optional[str] = None
    communication_preferences: Dict[str, bool] = Field(default_factory=lambda: {
        "email_reminders": True,
        "sms_reminders": True,
        "call_reminders": False,
        "marketing_emails": False
    })
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }
        schema_extra = {
            "example": {
                "first_name": "John",
                "last_name": "Doe",
                "date_of_birth": "1985-06-15",
                "gender": "male",
                "phone": "+1234567890",
                "email": "john.doe@email.com",
                "address": "123 Main St",
                "city": "Anytown",
                "state": "CA",
                "zip_code": "12345",
                "blood_type": "O+",
                "height": 175.0,
                "weight": 70.0,
                "emergency_contacts": [
                    {
                        "name": "Jane Doe",
                        "relationship": "Spouse",
                        "phone": "+1234567891",
                        "email": "jane.doe@email.com",
                        "is_primary": True
                    }
                ],
                "preferred_language": "English",
                "occupation": "Software Engineer"
            }
        }

class PatientResponse(BaseModel):
    """Response model for patient operations"""
    success: bool
    message: str
    patient: Optional[Patient] = None
    error: Optional[str] = None

class PatientSearchFilters(BaseModel):
    """Model for patient search and filtering"""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    patient_id: Optional[str] = None
    status: Optional[PatientStatus] = None
    age_min: Optional[int] = Field(None, ge=0, le=150)
    age_max: Optional[int] = Field(None, ge=0, le=150)
    gender: Optional[Gender] = None
    city: Optional[str] = None
    state: Optional[str] = None
    insurance_provider: Optional[InsuranceProvider] = None
    
    @validator('age_max')
    def validate_age_range(cls, v, values):
        if v and 'age_min' in values and values['age_min']:
            if v < values['age_min']:
                raise ValueError("Maximum age must be greater than minimum age")
        return v