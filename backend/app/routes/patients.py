# routes/patients.py
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime, date

from ..models.patient import (
    Patient, PatientCreate, PatientUpdate, PatientResponse,
    PatientSearchFilters, PatientStatus, Gender, BloodType
)
from ..services.mongodb_service import MongoDBService

router = APIRouter()

# Dependency injection for MongoDB service
async def get_mongodb_service():
    # This should return the MongoDB service instance
    # In practice, this would be injected from the main app
    pass

@router.get("/patients", response_model=List[Patient])
async def get_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    name: Optional[str] = Query(None, description="Search by patient name"),
    email: Optional[str] = Query(None, description="Search by email"),
    phone: Optional[str] = Query(None, description="Search by phone"),
    status: Optional[PatientStatus] = Query(None, description="Filter by status"),
    gender: Optional[Gender] = Query(None, description="Filter by gender"),
    age_min: Optional[int] = Query(None, ge=0, le=150, description="Minimum age"),
    age_max: Optional[int] = Query(None, ge=0, le=150, description="Maximum age"),
    city: Optional[str] = Query(None, description="Filter by city"),
    state: Optional[str] = Query(None, description="Filter by state"),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get patients with optional filtering"""
    try:
        # Build filters
        filters = {}
        
        if name:
            filters["$or"] = [
                {"first_name": {"$regex": name, "$options": "i"}},
                {"last_name": {"$regex": name, "$options": "i"}}
            ]
        
        if email:
            filters["email"] = {"$regex": email, "$options": "i"}
        
        if phone:
            filters["phone"] = {"$regex": phone, "$options": "i"}
        
        if status:
            filters["status"] = status
        
        if gender:
            filters["gender"] = gender
        
        if city:
            filters["city"] = {"$regex": city, "$options": "i"}
        
        if state:
            filters["state"] = {"$regex": state, "$options": "i"}
        
        # Age filtering requires calculating from date_of_birth
        if age_min or age_max:
            today = date.today()
            if age_max:
                min_birth_date = date(today.year - age_max - 1, today.month, today.day)
                filters["date_of_birth"] = {"$gte": min_birth_date}
            
            if age_min:
                max_birth_date = date(today.year - age_min, today.month, today.day)
                filters.setdefault("date_of_birth", {})["$lte"] = max_birth_date
        
        patients = await mongodb.get_patients(
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        return patients
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}", response_model=Patient)
async def get_patient(
    patient_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get a specific patient by ID"""
    try:
        patient = await mongodb.get_patient(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        return patient
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/patients", response_model=PatientResponse)
async def create_patient(
    patient: PatientCreate,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Create a new patient"""
    try:
        # Check if patient with same email already exists
        existing_patient = await mongodb.find_patient_by_email(patient.email)
        if existing_patient:
            return PatientResponse(
                success=False,
                message="Patient with this email already exists",
                error="Email already registered"
            )
        
        # Generate unique patient ID
        import uuid
        patient_data = patient.dict()
        patient_data["patient_id"] = f"PAT-{uuid.uuid4().hex[:8].upper()}"
        
        # Create the patient
        created_patient = await mongodb.create_patient(patient_data)
        
        return PatientResponse(
            success=True,
            message="Patient created successfully",
            patient=Patient(**created_patient)
        )
        
    except Exception as e:
        return PatientResponse(
            success=False,
            message="Failed to create patient",
            error=str(e)
        )

@router.put("/patients/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: str,
    patient_update: PatientUpdate,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Update an existing patient"""
    try:
        # Check if patient exists
        existing_patient = await mongodb.get_patient(patient_id)
        if not existing_patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        # Check email uniqueness if email is being updated
        update_data = patient_update.dict(exclude_unset=True)
        if "email" in update_data and update_data["email"] != existing_patient["email"]:
            email_exists = await mongodb.find_patient_by_email(update_data["email"])
            if email_exists:
                return PatientResponse(
                    success=False,
                    message="Email already registered to another patient",
                    error="Email conflict"
                )
        
        # Update the patient
        updated_patient = await mongodb.update_patient(patient_id, update_data)
        
        if not updated_patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        return PatientResponse(
            success=True,
            message="Patient updated successfully",
            patient=Patient(**updated_patient)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return PatientResponse(
            success=False,
            message="Failed to update patient",
            error=str(e)
        )

@router.delete("/patients/{patient_id}")
async def delete_patient(
    patient_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Delete a patient (soft delete by marking as inactive)"""
    try:
        # Instead of deleting, mark as inactive
        updated_patient = await mongodb.update_patient(
            patient_id, 
            {"status": PatientStatus.INACTIVE, "updated_at": datetime.utcnow()}
        )
        
        if not updated_patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        return {"message": "Patient deactivated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}/appointments")
async def get_patient_appointments(
    patient_id: str,
    include_cancelled: bool = Query(False, description="Include cancelled appointments"),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get all appointments for a specific patient"""
    try:
        # Verify patient exists
        patient = await mongodb.get_patient(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        # Build filters for appointments
        filters = {"patient_id": patient_id}
        if not include_cancelled:
            filters["status"] = {"$ne": "cancelled"}
        
        appointments = await mongodb.get_appointments(filters=filters)
        return appointments
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/search")
async def search_patients(
    q: str = Query(..., min_length=1, description="Search term"),
    limit: int = Query(50, ge=1, le=100),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Search patients by name, email, or phone"""
    try:
        # Search in multiple fields
        filters = {
            "$or": [
                {"first_name": {"$regex": q, "$options": "i"}},
                {"last_name": {"$regex": q, "$options": "i"}},
                {"email": {"$regex": q, "$options": "i"}},
                {"phone": {"$regex": q, "$options": "i"}},
                {"patient_id": {"$regex": q, "$options": "i"}}
            ]
        }
        
        patients = await mongodb.get_patients(filters=filters, limit=limit)
        return patients
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/stats")
async def get_patient_statistics(
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get patient statistics"""
    try:
        stats = await mongodb.get_patient_stats()
        
        # Additional statistics
        total_patients = await mongodb.get_patient_count()
        active_patients = await mongodb.get_patient_count({"status": "active"})
        
        # Age distribution
        age_distribution = await mongodb.get_patient_age_distribution()
        
        # Gender distribution
        gender_distribution = await mongodb.get_patient_gender_distribution()
        
        return {
            "total_patients": total_patients,
            "active_patients": active_patients,
            "inactive_patients": total_patients - active_patients,
            "age_distribution": age_distribution,
            "gender_distribution": gender_distribution,
            **stats
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/patients/{patient_id}/emergency-contact")
async def add_emergency_contact(
    patient_id: str,
    contact_data: dict,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Add emergency contact to patient"""
    try:
        patient = await mongodb.get_patient(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        # Add to emergency contacts list
        emergency_contacts = patient.get("emergency_contacts", [])
        emergency_contacts.append(contact_data)
        
        updated_patient = await mongodb.update_patient(
            patient_id, 
            {"emergency_contacts": emergency_contacts}
        )
        
        return PatientResponse(
            success=True,
            message="Emergency contact added successfully",
            patient=Patient(**updated_patient)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return PatientResponse(
            success=False,
            message="Failed to add emergency contact",
            error=str(e)
        )

@router.put("/patients/{patient_id}/medical-history")
async def update_medical_history(
    patient_id: str,
    medical_history: List[dict],
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Update patient's medical history"""
    try:
        patient = await mongodb.get_patient(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        updated_patient = await mongodb.update_patient(
            patient_id,
            {"medical_history": medical_history}
        )
        
        return PatientResponse(
            success=True,
            message="Medical history updated successfully",
            patient=Patient(**updated_patient)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return PatientResponse(
            success=False,
            message="Failed to update medical history",
            error=str(e)
        )

@router.get("/patients/by-email/{email}")
async def get_patient_by_email(
    email: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get patient by email address"""
    try:
        patient = await mongodb.find_patient_by_email(email)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        return Patient(**patient)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))