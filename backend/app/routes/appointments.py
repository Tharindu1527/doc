# routes/appointments.py - Fixed version with proper dependencies
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime, date

from ..models.appointment import (
    Appointment, AppointmentCreate, AppointmentUpdate, AppointmentResponse,
    AppointmentFilters, PaginationParams, AppointmentStatus
)
from ..services.mongodb_service import MongoDBService
from ..utils.logger import get_logger

logger = get_logger("appointments")
router = APIRouter()

@router.get("/appointments", response_model=List[dict])
async def get_appointments(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    doctor: Optional[str] = Query(None),
    status: Optional[AppointmentStatus] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    patient_name: Optional[str] = Query(None),
):
    """Get appointments with optional filtering"""
    try:
        # This will be injected by the main app
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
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
        
        appointments = await mongodb_service.get_appointments(
            skip=skip, 
            limit=limit, 
            filters=filters
        )
        
        return appointments
        
    except Exception as e:
        logger.error(f"Get appointments error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/{appointment_id}")
async def get_appointment(appointment_id: str):
    """Get a specific appointment by ID"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        appointment = await mongodb_service.get_appointment(appointment_id)
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return appointment
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get appointment error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/appointments", response_model=dict)
async def create_appointment(appointment: AppointmentCreate):
    """Create a new appointment"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        # Check for scheduling conflicts
        conflict = await mongodb_service.check_appointment_conflict(
            doctor=appointment.doctor,
            date=appointment.date,
            time=appointment.time
        )
        
        if conflict:
            return {
                "success": False,
                "message": "Scheduling conflict detected",
                "error": "The requested time slot is already booked"
            }
        
        # Create the appointment
        created_appointment = await mongodb_service.create_appointment(appointment)
        
        return {
            "success": True,
            "message": "Appointment created successfully",
            "appointment": created_appointment
        }
        
    except Exception as e:
        logger.error(f"Create appointment error: {str(e)}")
        return {
            "success": False,
            "message": "Failed to create appointment",
            "error": str(e)
        }

@router.put("/appointments/{appointment_id}")
async def update_appointment(
    appointment_id: str,
    appointment_update: AppointmentUpdate
):
    """Update an existing appointment"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        # Check if appointment exists
        existing_appointment = await mongodb_service.get_appointment(appointment_id)
        if not existing_appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        # Check for scheduling conflicts if date/time is being changed
        update_data = appointment_update.dict(exclude_unset=True)
        
        if "date" in update_data or "time" in update_data:
            new_date = update_data.get("date", existing_appointment["date"])
            new_time = update_data.get("time", existing_appointment["time"])
            new_doctor = update_data.get("doctor", existing_appointment["doctor"])
            
            conflict = await mongodb_service.check_appointment_conflict(
                doctor=new_doctor,
                date=new_date,
                time=new_time,
                exclude_id=appointment_id
            )
            
            if conflict:
                return {
                    "success": False,
                    "message": "Scheduling conflict detected",
                    "error": "The requested time slot is already booked"
                }
        
        # Update the appointment
        updated_appointment = await mongodb_service.update_appointment(appointment_id, update_data)
        
        if not updated_appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return {
            "success": True,
            "message": "Appointment updated successfully",
            "appointment": updated_appointment
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update appointment error: {str(e)}")
        return {
            "success": False,
            "message": "Failed to update appointment",
            "error": str(e)
        }

@router.delete("/appointments/{appointment_id}")
async def delete_appointment(appointment_id: str):
    """Delete an appointment"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        success = await mongodb_service.delete_appointment(appointment_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return {"message": "Appointment deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete appointment error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/doctor/{doctor_name}")
async def get_doctor_appointments(
    doctor_name: str,
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format")
):
    """Get appointments for a specific doctor"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        if date:
            # Get appointments for specific date
            appointments = await mongodb_service.get_doctor_schedule(doctor_name, date)
        else:
            # Get all appointments for the doctor
            filters = {"doctor": {"$regex": doctor_name, "$options": "i"}}
            appointments = await mongodb_service.get_appointments(filters=filters)
        
        return appointments
        
    except Exception as e:
        logger.error(f"Get doctor appointments error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/search")
async def search_appointments(
    q: str = Query(..., min_length=1, description="Search term"),
    limit: int = Query(50, ge=1, le=100)
):
    """Search appointments by patient name or doctor"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        appointments = await mongodb_service.search_appointments(q, limit)
        return appointments
        
    except Exception as e:
        logger.error(f"Search appointments error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/stats")
async def get_appointment_statistics():
    """Get appointment statistics"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        stats = await mongodb_service.get_appointment_stats()
        return stats
        
    except Exception as e:
        logger.error(f"Get appointment stats error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/appointments/{appointment_id}/confirm")
async def confirm_appointment(appointment_id: str):
    """Confirm a pending appointment"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        updated_appointment = await mongodb_service.update_appointment(
            appointment_id, 
            {"status": AppointmentStatus.CONFIRMED}
        )
        
        if not updated_appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return {
            "success": True,
            "message": "Appointment confirmed successfully",
            "appointment": updated_appointment
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Confirm appointment error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/appointments/{appointment_id}/cancel")
async def cancel_appointment(
    appointment_id: str,
    reason: Optional[str] = Query(None, description="Cancellation reason")
):
    """Cancel an appointment"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        update_data = {"status": AppointmentStatus.CANCELLED}
        if reason:
            update_data["cancellation_reason"] = reason
            update_data["cancelled_at"] = datetime.utcnow()
        
        updated_appointment = await mongodb_service.update_appointment(appointment_id, update_data)
        
        if not updated_appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        return {
            "success": True,
            "message": "Appointment cancelled successfully",
            "appointment": updated_appointment
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Cancel appointment error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/appointments/availability/{doctor_name}")
async def check_availability(
    doctor_name: str,
    date: str = Query(..., description="Date in YYYY-MM-DD format")
):
    """Check availability for a doctor on a specific date"""
    try:
        from ..main import mongodb_service
        
        if not mongodb_service:
            raise HTTPException(status_code=503, detail="Database service not available")
        
        # Get doctor's schedule for the date
        booked_appointments = await mongodb_service.get_doctor_schedule(doctor_name, date)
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
        logger.error(f"Check availability error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))