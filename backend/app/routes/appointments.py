# routes/appointments.py
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime, date

from ..models.appointment import (
    Appointment, AppointmentCreate, AppointmentUpdate, AppointmentResponse,
    AppointmentFilters, PaginationParams, AppointmentStatus
)
from ..services.mongodb_service import MongoDBService

router = APIRouter()

# This would typically be injected as a dependency
# For now, we'll assume it's passed from the main app
async def get_mongodb_service():
    # This should return the MongoDB service instance
    # In practice, this would be injected from the main app
    pass

@router.get("/appointments", response_model=List[Appointment])
async def get_appointments(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    doctor: Optional[str] = Query(None),
    status: Optional[AppointmentStatus] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    patient_name: Optional[str] = Query(None),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get appointments with optional filtering"""
    try:
        # Build filters
        filters = {}
        if doctor:
            filters["doctor"] = {"$regex": doctor, "$options": "i"}
        if status:
            filters["status"] = status
        if date_from:
            filters.setdefault("date", {})["$gte"] = date_from
        if date_to:
            filters.setdefault("date", {})["$lte"] = date_to
        if patient_name:
            filters["patient_name"] = {"$regex": patient_name, "$options": "i"}
        
        appointments = await mongodb.get_appointments(
            skip=skip, 
            limit=limit, 
            filters=filters
        )
        
        return appointments
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/{appointment_id}", response_model=Appointment)
async def get_appointment(
    appointment_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get a specific appointment by ID"""
    try:
        appointment = await mongodb.get_appointment(appointment_id)
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return appointment
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/appointments", response_model=AppointmentResponse)
async def create_appointment(
    appointment: AppointmentCreate,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Create a new appointment"""
    try:
        # Check for scheduling conflicts
        conflict = await mongodb.check_appointment_conflict(
            doctor=appointment.doctor,
            date=appointment.date,
            time=appointment.time
        )
        
        if conflict:
            return AppointmentResponse(
                success=False,
                message="Scheduling conflict detected",
                error="The requested time slot is already booked"
            )
        
        # Create the appointment
        created_appointment = await mongodb.create_appointment(appointment)
        
        return AppointmentResponse(
            success=True,
            message="Appointment created successfully",
            appointment=Appointment(**created_appointment)
        )
        
    except Exception as e:
        return AppointmentResponse(
            success=False,
            message="Failed to create appointment",
            error=str(e)
        )

@router.put("/appointments/{appointment_id}", response_model=AppointmentResponse)
async def update_appointment(
    appointment_id: str,
    appointment_update: AppointmentUpdate,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Update an existing appointment"""
    try:
        # Check if appointment exists
        existing_appointment = await mongodb.get_appointment(appointment_id)
        if not existing_appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        # Check for scheduling conflicts if date/time is being changed
        update_data = appointment_update.dict(exclude_unset=True)
        
        if "date" in update_data or "time" in update_data:
            new_date = update_data.get("date", existing_appointment["date"])
            new_time = update_data.get("time", existing_appointment["time"])
            new_doctor = update_data.get("doctor", existing_appointment["doctor"])
            
            conflict = await mongodb.check_appointment_conflict(
                doctor=new_doctor,
                date=new_date,
                time=new_time,
                exclude_id=appointment_id
            )
            
            if conflict:
                return AppointmentResponse(
                    success=False,
                    message="Scheduling conflict detected",
                    error="The requested time slot is already booked"
                )
        
        # Update the appointment
        updated_appointment = await mongodb.update_appointment(appointment_id, update_data)
        
        if not updated_appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return AppointmentResponse(
            success=True,
            message="Appointment updated successfully",
            appointment=Appointment(**updated_appointment)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return AppointmentResponse(
            success=False,
            message="Failed to update appointment",
            error=str(e)
        )

@router.delete("/appointments/{appointment_id}")
async def delete_appointment(
    appointment_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Delete an appointment"""
    try:
        success = await mongodb.delete_appointment(appointment_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return {"message": "Appointment deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/doctor/{doctor_name}")
async def get_doctor_appointments(
    doctor_name: str,
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format"),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get appointments for a specific doctor"""
    try:
        if date:
            # Get appointments for specific date
            appointments = await mongodb.get_doctor_schedule(doctor_name, date)
        else:
            # Get all appointments for the doctor
            filters = {"doctor": {"$regex": doctor_name, "$options": "i"}}
            appointments = await mongodb.get_appointments(filters=filters)
        
        return appointments
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/search")
async def search_appointments(
    q: str = Query(..., min_length=1, description="Search term"),
    limit: int = Query(50, ge=1, le=100),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Search appointments by patient name or doctor"""
    try:
        appointments = await mongodb.search_appointments(q, limit)
        return appointments
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/stats")
async def get_appointment_statistics(
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get appointment statistics"""
    try:
        stats = await mongodb.get_appointment_stats()
        return stats
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/appointments/{appointment_id}/confirm")
async def confirm_appointment(
    appointment_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Confirm a pending appointment"""
    try:
        updated_appointment = await mongodb.update_appointment(
            appointment_id, 
            {"status": AppointmentStatus.CONFIRMED}
        )
        
        if not updated_appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return AppointmentResponse(
            success=True,
            message="Appointment confirmed successfully",
            appointment=Appointment(**updated_appointment)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/appointments/{appointment_id}/cancel")
async def cancel_appointment(
    appointment_id: str,
    reason: Optional[str] = Query(None, description="Cancellation reason"),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Cancel an appointment"""
    try:
        update_data = {"status": AppointmentStatus.CANCELLED}
        if reason:
            update_data["cancellation_reason"] = reason
            update_data["cancelled_at"] = datetime.utcnow()
        
        updated_appointment = await mongodb.update_appointment(appointment_id, update_data)
        
        if not updated_appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return AppointmentResponse(
            success=True,
            message="Appointment cancelled successfully",
            appointment=Appointment(**updated_appointment)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/availability/{doctor_name}")
async def check_availability(
    doctor_name: str,
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Check availability for a doctor on a specific date"""
    try:
        # Get doctor's schedule for the date
        booked_appointments = await mongodb.get_doctor_schedule(doctor_name, date)
        booked_times = [apt["time"] for apt in booked_appointments]
        
        # Generate available time slots (9 AM to 5 PM, 30-minute intervals)
        available_slots = []
        start_hour = 9
        end_hour = 17
        
        for hour in range(start_hour, end_hour):
            for minute in [0, 30]:
                time_slot = f"{hour:02d}:{minute:02d}"
                if time_slot not in booked_times:
                    available_slots.append(time_slot)
        
        return {
            "date": date,
            "doctor": doctor_name,
            "available_slots": available_slots,
            "booked_appointments": len(booked_appointments)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))