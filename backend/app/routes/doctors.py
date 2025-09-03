# routes/doctors.py
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime, date, time, timedelta

from ..models.doctor import (
    Doctor, DoctorCreate, DoctorUpdate, DoctorResponse,
    DoctorSearchFilters, DoctorStatus, Specialty, DoctorAvailability,
    WorkingHours, WeekDay
)
from ..services.mongodb_service import MongoDBService

router = APIRouter()

# Dependency injection for MongoDB service
async def get_mongodb_service():
    # This should return the MongoDB service instance
    # In practice, this would be injected from the main app
    pass

@router.get("/doctors", response_model=List[Doctor])
async def get_doctors(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    name: Optional[str] = Query(None, description="Search by doctor name"),
    specialty: Optional[Specialty] = Query(None, description="Filter by specialty"),
    city: Optional[str] = Query(None, description="Filter by city"),
    state: Optional[str] = Query(None, description="Filter by state"),
    available: Optional[bool] = Query(None, description="Filter by availability"),
    status: Optional[DoctorStatus] = Query(None, description="Filter by status"),
    min_experience: Optional[int] = Query(None, ge=0, description="Minimum years of experience"),
    max_fee: Optional[float] = Query(None, ge=0, description="Maximum consultation fee"),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get doctors with optional filtering"""
    try:
        # Build filters
        filters = {}
        
        if name:
            filters["$or"] = [
                {"first_name": {"$regex": name, "$options": "i"}},
                {"last_name": {"$regex": name, "$options": "i"}}
            ]
        
        if specialty:
            filters["$or"] = [
                {"primary_specialty": specialty},
                {"subspecialties": {"$in": [specialty]}}
            ]
        
        if city:
            filters["office_city"] = {"$regex": city, "$options": "i"}
        
        if state:
            filters["office_state"] = {"$regex": state, "$options": "i"}
        
        if available is not None:
            filters["available"] = available
        
        if status:
            filters["status"] = status
        
        if min_experience is not None:
            filters["years_of_experience"] = {"$gte": min_experience}
        
        if max_fee is not None:
            filters["consultation_fee"] = {"$lte": max_fee}
        
        doctors = await mongodb.get_doctors(
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        return doctors
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/doctors/{doctor_id}", response_model=Doctor)
async def get_doctor(
    doctor_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get a specific doctor by ID"""
    try:
        doctor = await mongodb.get_doctor(doctor_id)
        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        return doctor
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/doctors", response_model=DoctorResponse)
async def create_doctor(
    doctor: DoctorCreate,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Create a new doctor"""
    try:
        # Check if doctor with same email already exists
        existing_doctor = await mongodb.find_doctor_by_email(doctor.email)
        if existing_doctor:
            return DoctorResponse(
                success=False,
                message="Doctor with this email already exists",
                error="Email already registered"
            )
        
        # Generate unique doctor ID
        import uuid
        doctor_data = doctor.dict()
        doctor_data["doctor_id"] = f"DOC-{uuid.uuid4().hex[:8].upper()}"
        
        # Set default working hours if not provided
        if not doctor_data.get("working_hours"):
            doctor_data["working_hours"] = [
                {
                    "day": "monday",
                    "start_time": "09:00:00",
                    "end_time": "17:00:00",
                    "is_working": True
                },
                {
                    "day": "tuesday", 
                    "start_time": "09:00:00",
                    "end_time": "17:00:00",
                    "is_working": True
                },
                {
                    "day": "wednesday",
                    "start_time": "09:00:00", 
                    "end_time": "17:00:00",
                    "is_working": True
                },
                {
                    "day": "thursday",
                    "start_time": "09:00:00",
                    "end_time": "17:00:00", 
                    "is_working": True
                },
                {
                    "day": "friday",
                    "start_time": "09:00:00",
                    "end_time": "17:00:00",
                    "is_working": True
                },
                {
                    "day": "saturday",
                    "start_time": "09:00:00",
                    "end_time": "13:00:00",
                    "is_working": False
                },
                {
                    "day": "sunday",
                    "start_time": "09:00:00",
                    "end_time": "13:00:00",
                    "is_working": False
                }
            ]
        
        # Create the doctor
        created_doctor = await mongodb.create_doctor(doctor_data)
        
        return DoctorResponse(
            success=True,
            message="Doctor created successfully",
            doctor=Doctor(**created_doctor)
        )
        
    except Exception as e:
        return DoctorResponse(
            success=False,
            message="Failed to create doctor",
            error=str(e)
        )

@router.put("/doctors/{doctor_id}", response_model=DoctorResponse)
async def update_doctor(
    doctor_id: str,
    doctor_update: DoctorUpdate,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Update an existing doctor"""
    try:
        # Check if doctor exists
        existing_doctor = await mongodb.get_doctor(doctor_id)
        if not existing_doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        # Check email uniqueness if email is being updated
        update_data = doctor_update.dict(exclude_unset=True)
        if "email" in update_data and update_data["email"] != existing_doctor["email"]:
            email_exists = await mongodb.find_doctor_by_email(update_data["email"])
            if email_exists:
                return DoctorResponse(
                    success=False,
                    message="Email already registered to another doctor",
                    error="Email conflict"
                )
        
        # Update the doctor
        updated_doctor = await mongodb.update_doctor(doctor_id, update_data)
        
        if not updated_doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        return DoctorResponse(
            success=True,
            message="Doctor updated successfully",
            doctor=Doctor(**updated_doctor)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return DoctorResponse(
            success=False,
            message="Failed to update doctor",
            error=str(e)
        )

@router.delete("/doctors/{doctor_id}")
async def delete_doctor(
    doctor_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Delete a doctor (soft delete by marking as inactive)"""
    try:
        # Instead of deleting, mark as inactive
        updated_doctor = await mongodb.update_doctor(
            doctor_id,
            {"status": DoctorStatus.INACTIVE, "available": False, "updated_at": datetime.utcnow()}
        )
        
        if not updated_doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        return {"message": "Doctor deactivated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/doctors/{doctor_id}/appointments")
async def get_doctor_appointments(
    doctor_id: str,
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format"),
    include_cancelled: bool = Query(False, description="Include cancelled appointments"),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get all appointments for a specific doctor"""
    try:
        # Verify doctor exists
        doctor = await mongodb.get_doctor(doctor_id)
        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        # Use doctor's full name for appointment search
        doctor_name = f"{doctor['title']} {doctor['last_name']}"
        
        if date:
            # Get appointments for specific date
            appointments = await mongodb.get_doctor_schedule(doctor_name, date)
        else:
            # Get all appointments for the doctor
            filters = {"doctor": {"$regex": doctor_name, "$options": "i"}}
            if not include_cancelled:
                filters["status"] = {"$ne": "cancelled"}
            appointments = await mongodb.get_appointments(filters=filters)
        
        return appointments
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/doctors/{doctor_id}/availability")
async def get_doctor_availability(
    doctor_id: str,
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get doctor's availability for a specific date"""
    try:
        # Verify doctor exists
        doctor = await mongodb.get_doctor(doctor_id)
        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        # Get doctor's working hours for the day
        target_date = datetime.strptime(date, "%Y-%m-%d").date()
        weekday = target_date.strftime("%A").lower()
        
        working_hours = None
        for hours in doctor.get("working_hours", []):
            if hours["day"] == weekday:
                working_hours = hours
                break
        
        if not working_hours or not working_hours.get("is_working", True):
            return DoctorAvailability(
                doctor_id=doctor_id,
                date=target_date,
                is_working_day=False,
                available_slots=[],
                booked_slots=[],
                working_hours=working_hours
            )
        
        # Get booked appointments for the date
        doctor_name = f"{doctor['title']} {doctor['last_name']}"
        booked_appointments = await mongodb.get_doctor_schedule(doctor_name, date)
        booked_slots = [apt["time"] for apt in booked_appointments if apt.get("status") != "cancelled"]
        
        # Generate available slots
        available_slots = []
        start_time = datetime.strptime(working_hours["start_time"], "%H:%M:%S").time()
        end_time = datetime.strptime(working_hours["end_time"], "%H:%M:%S").time()
        
        # 30-minute appointment slots
        current_time = datetime.combine(target_date, start_time)
        end_datetime = datetime.combine(target_date, end_time)
        
        while current_time < end_datetime:
            time_slot = current_time.strftime("%H:%M")
            if time_slot not in booked_slots:
                available_slots.append(time_slot)
            current_time += timedelta(minutes=30)
        
        return DoctorAvailability(
            doctor_id=doctor_id,
            date=target_date,
            available_slots=available_slots,
            booked_slots=booked_slots,
            working_hours=working_hours,
            is_working_day=True
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Invalid date format")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/doctors/{doctor_id}/working-hours")
async def update_working_hours(
    doctor_id: str,
    working_hours: List[WorkingHours],
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Update doctor's working hours"""
    try:
        doctor = await mongodb.get_doctor(doctor_id)
        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        # Convert working hours to dict format for storage
        working_hours_data = [hours.dict() for hours in working_hours]
        
        updated_doctor = await mongodb.update_doctor(
            doctor_id,
            {"working_hours": working_hours_data}
        )
        
        return DoctorResponse(
            success=True,
            message="Working hours updated successfully",
            doctor=Doctor(**updated_doctor)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return DoctorResponse(
            success=False,
            message="Failed to update working hours",
            error=str(e)
        )

@router.get("/doctors/search")
async def search_doctors(
    q: str = Query(..., min_length=1, description="Search term"),
    limit: int = Query(50, ge=1, le=100),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Search doctors by name, specialty, or hospital affiliation"""
    try:
        # Search in multiple fields
        filters = {
            "$or": [
                {"first_name": {"$regex": q, "$options": "i"}},
                {"last_name": {"$regex": q, "$options": "i"}},
                {"primary_specialty": {"$regex": q, "$options": "i"}},
                {"subspecialties": {"$regex": q, "$options": "i"}},
                {"hospital_affiliations": {"$regex": q, "$options": "i"}},
                {"doctor_id": {"$regex": q, "$options": "i"}}
            ]
        }
        
        doctors = await mongodb.get_doctors(filters=filters, limit=limit)
        return doctors
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/doctors/stats")
async def get_doctor_statistics(
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get doctor statistics"""
    try:
        stats = await mongodb.get_doctor_stats()
        
        # Additional statistics
        total_doctors = await mongodb.get_doctor_count()
        available_doctors = await mongodb.get_doctor_count({"available": True, "status": "active"})
        
        # Specialty distribution
        specialty_distribution = await mongodb.get_doctor_specialty_distribution()
        
        return {
            "total_doctors": total_doctors,
            "available_doctors": available_doctors,
            "unavailable_doctors": total_doctors - available_doctors,
            "specialty_distribution": specialty_distribution,
            **stats
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/doctors/specialties")
async def get_specialties():
    """Get list of available medical specialties"""
    return {
        "specialties": [
            {"value": specialty.value, "label": specialty.value.replace("_", " ").title()}
            for specialty in Specialty
        ]
    }

@router.post("/doctors/{doctor_id}/toggle-availability")
async def toggle_doctor_availability(
    doctor_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Toggle doctor's availability status"""
    try:
        doctor = await mongodb.get_doctor(doctor_id)
        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        new_availability = not doctor.get("available", True)
        
        updated_doctor = await mongodb.update_doctor(
            doctor_id,
            {"available": new_availability}
        )
        
        status_message = "available" if new_availability else "unavailable"
        
        return DoctorResponse(
            success=True,
            message=f"Doctor marked as {status_message}",
            doctor=Doctor(**updated_doctor)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return DoctorResponse(
            success=False,
            message="Failed to toggle availability",
            error=str(e)
        )

@router.get("/doctors/{doctor_id}/stats")
async def get_doctor_personal_stats(
    doctor_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get statistics for a specific doctor"""
    try:
        doctor = await mongodb.get_doctor(doctor_id)
        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        doctor_name = f"{doctor['title']} {doctor['last_name']}"
        
        # Get appointment statistics
        today = date.today().isoformat()
        week_start = (date.today() - timedelta(days=date.today().weekday())).isoformat()
        month_start = date.today().replace(day=1).isoformat()
        
        # Today's appointments
        today_appointments = await mongodb.get_appointments(filters={
            "doctor": doctor_name,
            "date": today,
            "status": {"$ne": "cancelled"}
        })
        
        # This week's appointments
        week_appointments = await mongodb.get_appointments(filters={
            "doctor": doctor_name,
            "date": {"$gte": week_start, "$lte": today},
            "status": {"$ne": "cancelled"}
        })
        
        # This month's appointments
        month_appointments = await mongodb.get_appointments(filters={
            "doctor": doctor_name,
            "date": {"$gte": month_start},
            "status": {"$ne": "cancelled"}
        })
        
        # Upcoming appointments
        upcoming_appointments = await mongodb.get_appointments(filters={
            "doctor": doctor_name,
            "date": {"$gt": today},
            "status": {"$in": ["confirmed", "pending"]}
        })
        
        return {
            "doctor_id": doctor_id,
            "doctor_name": doctor_name,
            "appointments_today": len(today_appointments),
            "appointments_this_week": len(week_appointments),
            "appointments_this_month": len(month_appointments),
            "upcoming_appointments": len(upcoming_appointments),
            "total_patients": doctor.get("total_patients", 0),
            "average_rating": doctor.get("average_rating"),
            "total_reviews": doctor.get("total_reviews", 0),
            "years_of_experience": doctor.get("years_of_experience", 0),
            "consultation_fee": doctor.get("consultation_fee")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/doctors/available-now")
async def get_available_doctors_now(
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get doctors available right now"""
    try:
        current_time = datetime.now()
        current_day = current_time.strftime("%A").lower()
        current_hour_minute = current_time.strftime("%H:%M")
        
        # Get all active and available doctors
        filters = {
            "status": "active",
            "available": True,
            "working_hours": {
                "$elemMatch": {
                    "day": current_day,
                    "is_working": True,
                    "start_time": {"$lte": current_hour_minute},
                    "end_time": {"$gt": current_hour_minute}
                }
            }
        }
        
        available_doctors = await mongodb.get_doctors(filters=filters)
        return available_doctors
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))