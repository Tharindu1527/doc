# services/mongodb_service.py - FIXED VERSION
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import IndexModel, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError, OperationFailure
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import os
from bson import ObjectId

from ..models.appointment import Appointment, AppointmentCreate, AppointmentUpdate

class MongoDBService:
    """Service for MongoDB database operations"""
    
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.client: Optional[AsyncIOMotorClient] = None
        self.db = None
        
        # Collection names
        self.appointments_collection = "appointments"
        self.patients_collection = "patients"
        self.doctors_collection = "doctors"
        self.conversations_collection = "conversations"
        self.analytics_collection = "analytics"
    
    async def connect(self):
        """Connect to MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_string)
            self.db = self.client.doctalk_ai
            
            # Create indexes for better performance (with proper error handling)
            await self._create_indexes_safely()
            
            # Test connection
            await self.client.admin.command('ping')
            print("✅ Connected to MongoDB successfully")
            
        except Exception as e:
            print(f"❌ MongoDB connection error: {str(e)}")
            raise
    
    async def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            print("👋 Disconnected from MongoDB")
    
    async def _create_indexes_safely(self):
        """Create database indexes with proper error handling"""
        try:
            # Appointments indexes
            try:
                appointments_indexes = [
                    IndexModel([("date", ASCENDING), ("time", ASCENDING)]),
                    IndexModel([("patient_id", ASCENDING)]),
                    IndexModel([("doctor", ASCENDING)]),
                    IndexModel([("status", ASCENDING)]),
                    IndexModel([("created_at", DESCENDING)])
                ]
                await self.db[self.appointments_collection].create_indexes(appointments_indexes)
            except OperationFailure as e:
                if "IndexKeySpecsConflict" not in str(e):
                    print(f"⚠️ Appointments index creation warning: {str(e)}")
            
            # Patients indexes (handle existing unique constraints)
            try:
                # Drop existing problematic indexes first
                try:
                    await self.db[self.patients_collection].drop_index("email_1")
                except:
                    pass  # Index might not exist
                
                patients_indexes = [
                    IndexModel([("email", ASCENDING)], unique=True, name="email_unique_idx"),
                    IndexModel([("phone", ASCENDING)]),
                    IndexModel([("patient_id", ASCENDING)], unique=True, name="patient_id_unique_idx")
                ]
                await self.db[self.patients_collection].create_indexes(patients_indexes)
            except OperationFailure as e:
                if "IndexKeySpecsConflict" not in str(e):
                    print(f"⚠️ Patients index creation warning: {str(e)}")
            
            # Doctors indexes
            try:
                doctors_indexes = [
                    IndexModel([("email", ASCENDING)], unique=True, name="doctor_email_unique_idx"),
                    IndexModel([("doctor_id", ASCENDING)], unique=True, name="doctor_id_unique_idx"),
                    IndexModel([("name", ASCENDING)]),
                    IndexModel([("primary_specialty", ASCENDING)]),
                    IndexModel([("available", ASCENDING)])
                ]
                await self.db[self.doctors_collection].create_indexes(doctors_indexes)
            except OperationFailure as e:
                if "IndexKeySpecsConflict" not in str(e):
                    print(f"⚠️ Doctors index creation warning: {str(e)}")
            
            # Conversations indexes
            try:
                conversations_indexes = [
                    IndexModel([("session_id", ASCENDING)]),
                    IndexModel([("timestamp", DESCENDING)]),
                    IndexModel([("user_input", "text")])
                ]
                await self.db[self.conversations_collection].create_indexes(conversations_indexes)
            except OperationFailure as e:
                if "IndexKeySpecsConflict" not in str(e):
                    print(f"⚠️ Conversations index creation warning: {str(e)}")
            
            print("✅ Database indexes created/verified successfully")
            
        except Exception as e:
            print(f"⚠️ Index creation error: {str(e)}")
            # Continue without failing - indexes are for performance only
    
    # Appointment operations (unchanged)
    async def create_appointment(self, appointment: AppointmentCreate) -> Dict:
        """Create a new appointment"""
        try:
            appointment_data = appointment.dict()
            appointment_data.update({
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "status": "pending"
            })
            
            result = await self.db[self.appointments_collection].insert_one(appointment_data)
            
            # Return the created appointment
            created_appointment = await self.db[self.appointments_collection].find_one(
                {"_id": result.inserted_id}
            )
            created_appointment["_id"] = str(created_appointment["_id"])
            
            return created_appointment
            
        except Exception as e:
            print(f"Create appointment error: {str(e)}")
            raise
    
    async def get_appointments(self, 
                             skip: int = 0, 
                             limit: int = 100,
                             filters: Optional[Dict] = None) -> List[Dict]:
        """Get appointments with optional filtering"""
        try:
            query = filters or {}
            
            cursor = self.db[self.appointments_collection].find(query).sort("date", ASCENDING).skip(skip).limit(limit)
            appointments = await cursor.to_list(length=None)
            
            # Convert ObjectId to string
            for appointment in appointments:
                appointment["_id"] = str(appointment["_id"])
            
            return appointments
            
        except Exception as e:
            print(f"Get appointments error: {str(e)}")
            return []
    
    async def get_appointment(self, appointment_id: str) -> Optional[Dict]:
        """Get a specific appointment by ID"""
        try:
            appointment = await self.db[self.appointments_collection].find_one(
                {"_id": ObjectId(appointment_id)}
            )
            
            if appointment:
                appointment["_id"] = str(appointment["_id"])
            
            return appointment
            
        except Exception as e:
            print(f"Get appointment error: {str(e)}")
            return None
    
    async def update_appointment(self, appointment_id: str, update_data: Dict) -> Optional[Dict]:
        """Update an appointment"""
        try:
            update_data["updated_at"] = datetime.utcnow()
            
            result = await self.db[self.appointments_collection].update_one(
                {"_id": ObjectId(appointment_id)},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                return await self.get_appointment(appointment_id)
            
            return None
            
        except Exception as e:
            print(f"Update appointment error: {str(e)}")
            return None
    
    async def delete_appointment(self, appointment_id: str) -> bool:
        """Delete an appointment"""
        try:
            result = await self.db[self.appointments_collection].delete_one(
                {"_id": ObjectId(appointment_id)}
            )
            
            return result.deleted_count > 0
            
        except Exception as e:
            print(f"Delete appointment error: {str(e)}")
            return False
    
    # Patient operations
    async def create_patient(self, patient_data: Dict) -> Dict:
        """Create a new patient"""
        try:
            patient_data.update({
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "status": "active"
            })
            
            result = await self.db[self.patients_collection].insert_one(patient_data)
            
            created_patient = await self.db[self.patients_collection].find_one(
                {"_id": result.inserted_id}
            )
            created_patient["_id"] = str(created_patient["_id"])
            
            return created_patient
            
        except Exception as e:
            print(f"Create patient error: {str(e)}")
            raise
    
    async def get_patients(self, skip: int = 0, limit: int = 100, filters: Optional[Dict] = None) -> List[Dict]:
        """Get all patients"""
        try:
            query = filters or {}
            cursor = self.db[self.patients_collection].find(query).skip(skip).limit(limit)
            patients = await cursor.to_list(length=None)
            
            for patient in patients:
                patient["_id"] = str(patient["_id"])
            
            return patients
            
        except Exception as e:
            print(f"Get patients error: {str(e)}")
            return []
    
    async def get_patient(self, patient_id: str) -> Optional[Dict]:
        """Get a specific patient by ID"""
        try:
            patient = await self.db[self.patients_collection].find_one(
                {"_id": ObjectId(patient_id)}
            )
            
            if patient:
                patient["_id"] = str(patient["_id"])
            
            return patient
            
        except Exception as e:
            print(f"Get patient error: {str(e)}")
            return None
    
    async def update_patient(self, patient_id: str, update_data: Dict) -> Optional[Dict]:
        """Update a patient"""
        try:
            update_data["updated_at"] = datetime.utcnow()
            
            result = await self.db[self.patients_collection].update_one(
                {"_id": ObjectId(patient_id)},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                return await self.get_patient(patient_id)
            
            return None
            
        except Exception as e:
            print(f"Update patient error: {str(e)}")
            return None
    
    async def find_patient_by_email(self, email: str) -> Optional[Dict]:
        """Find patient by email"""
        try:
            patient = await self.db[self.patients_collection].find_one({"email": email})
            
            if patient:
                patient["_id"] = str(patient["_id"])
            
            return patient
            
        except Exception as e:
            print(f"Find patient by email error: {str(e)}")
            return None
    
    # Doctor operations
    async def create_doctor(self, doctor_data: Dict) -> Dict:
        """Create a new doctor"""
        try:
            doctor_data.update({
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "available": True,
                "status": "active"
            })
            
            result = await self.db[self.doctors_collection].insert_one(doctor_data)
            
            created_doctor = await self.db[self.doctors_collection].find_one(
                {"_id": result.inserted_id}
            )
            created_doctor["_id"] = str(created_doctor["_id"])
            
            return created_doctor
            
        except Exception as e:
            print(f"Create doctor error: {str(e)}")
            raise
    
    async def get_doctors(self, skip: int = 0, limit: int = 100, filters: Optional[Dict] = None) -> List[Dict]:
        """Get all doctors"""
        try:
            query = filters or {}
            cursor = self.db[self.doctors_collection].find(query).skip(skip).limit(limit)
            doctors = await cursor.to_list(length=None)
            
            for doctor in doctors:
                doctor["_id"] = str(doctor["_id"])
            
            return doctors
            
        except Exception as e:
            print(f"Get doctors error: {str(e)}")
            return []
    
    async def get_doctor(self, doctor_id: str) -> Optional[Dict]:
        """Get a specific doctor by ID"""
        try:
            doctor = await self.db[self.doctors_collection].find_one(
                {"_id": ObjectId(doctor_id)}
            )
            
            if doctor:
                doctor["_id"] = str(doctor["_id"])
            
            return doctor
            
        except Exception as e:
            print(f"Get doctor error: {str(e)}")
            return None
    
    async def update_doctor(self, doctor_id: str, update_data: Dict) -> Optional[Dict]:
        """Update a doctor"""
        try:
            update_data["updated_at"] = datetime.utcnow()
            
            result = await self.db[self.doctors_collection].update_one(
                {"_id": ObjectId(doctor_id)},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                return await self.get_doctor(doctor_id)
            
            return None
            
        except Exception as e:
            print(f"Update doctor error: {str(e)}")
            return None
    
    async def find_doctor_by_email(self, email: str) -> Optional[Dict]:
        """Find doctor by email"""
        try:
            doctor = await self.db[self.doctors_collection].find_one({"email": email})
            
            if doctor:
                doctor["_id"] = str(doctor["_id"])
            
            return doctor
            
        except Exception as e:
            print(f"Find doctor by email error: {str(e)}")
            return None
    
    async def get_available_doctors(self) -> List[Dict]:
        """Get all available doctors"""
        try:
            cursor = self.db[self.doctors_collection].find({"available": True, "status": "active"})
            doctors = await cursor.to_list(length=None)
            
            for doctor in doctors:
                doctor["_id"] = str(doctor["_id"])
            
            return doctors
            
        except Exception as e:
            print(f"Get available doctors error: {str(e)}")
            return []
    
    async def find_doctor_by_name(self, name: str) -> Optional[Dict]:
        """Find doctor by name"""
        try:
            # Try different name variations
            patterns = [
                {"name": {"$regex": name, "$options": "i"}},
                {"first_name": {"$regex": name, "$options": "i"}},
                {"last_name": {"$regex": name, "$options": "i"}},
                {"$or": [
                    {"first_name": {"$regex": name, "$options": "i"}},
                    {"last_name": {"$regex": name, "$options": "i"}}
                ]}
            ]
            
            for pattern in patterns:
                doctor = await self.db[self.doctors_collection].find_one(pattern)
                if doctor:
                    doctor["_id"] = str(doctor["_id"])
                    return doctor
            
            return None
            
        except Exception as e:
            print(f"Find doctor by name error: {str(e)}")
            return None
    
    # Conversation logging
    async def log_conversation(self, conversation_data: Dict) -> str:
        """Log a voice conversation"""
        try:
            conversation_data.update({
                "timestamp": datetime.utcnow()
            })
            
            result = await self.db[self.conversations_collection].insert_one(conversation_data)
            return str(result.inserted_id)
            
        except Exception as e:
            print(f"Log conversation error: {str(e)}")
            return ""
    
    async def get_conversation_logs(self, session_id: str = None, limit: int = 50) -> List[Dict]:
        """Get conversation logs"""
        try:
            query = {}
            if session_id:
                query["session_id"] = session_id
            
            cursor = self.db[self.conversations_collection].find(query).sort("timestamp", DESCENDING).limit(limit)
            conversations = await cursor.to_list(length=None)
            
            for conversation in conversations:
                conversation["_id"] = str(conversation["_id"])
            
            return conversations
            
        except Exception as e:
            print(f"Get conversation logs error: {str(e)}")
            return []
    
    async def clear_conversation_logs(self, session_id: str) -> int:
        """Clear conversation logs for a session"""
        try:
            result = await self.db[self.conversations_collection].delete_many({
                "session_id": session_id
            })
            return result.deleted_count
            
        except Exception as e:
            print(f"Clear conversation logs error: {str(e)}")
            return 0
    
    # Analytics and reporting
    async def get_appointment_stats(self) -> Dict:
        """Get appointment statistics"""
        try:
            # Total appointments
            total_appointments = await self.db[self.appointments_collection].count_documents({})
            
            # Today's appointments
            today = datetime.now().strftime("%Y-%m-%d")
            today_appointments = await self.db[self.appointments_collection].count_documents({
                "date": today
            })
            
            # This week's appointments
            week_start = datetime.now() - timedelta(days=datetime.now().weekday())
            week_end = week_start + timedelta(days=7)
            
            week_appointments = await self.db[self.appointments_collection].count_documents({
                "date": {
                    "$gte": week_start.strftime("%Y-%m-%d"),
                    "$lt": week_end.strftime("%Y-%m-%d")
                }
            })
            
            # Status breakdown
            status_pipeline = [
                {"$group": {"_id": "$status", "count": {"$sum": 1}}}
            ]
            status_cursor = self.db[self.appointments_collection].aggregate(status_pipeline)
            status_breakdown = {doc["_id"]: doc["count"] async for doc in status_cursor}
            
            return {
                "total_appointments": total_appointments,
                "today_appointments": today_appointments,
                "week_appointments": week_appointments,
                "status_breakdown": status_breakdown
            }
            
        except Exception as e:
            print(f"Get appointment stats error: {str(e)}")
            return {}
    
    async def get_patient_stats(self) -> Dict:
        """Get patient statistics"""
        try:
            total_patients = await self.db[self.patients_collection].count_documents({})
            
            # New patients this month
            month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            new_patients_this_month = await self.db[self.patients_collection].count_documents({
                "created_at": {"$gte": month_start}
            })
            
            return {
                "total_patients": total_patients,
                "new_patients_this_month": new_patients_this_month
            }
            
        except Exception as e:
            print(f"Get patient stats error: {str(e)}")
            return {}
    
    async def get_doctor_stats(self) -> Dict:
        """Get doctor statistics"""
        try:
            total_doctors = await self.db[self.doctors_collection].count_documents({})
            available_doctors = await self.db[self.doctors_collection].count_documents({"available": True})
            
            return {
                "total_doctors": total_doctors,
                "available_doctors": available_doctors
            }
            
        except Exception as e:
            print(f"Get doctor stats error: {str(e)}")
            return {}
    
    async def get_patient_count(self, filters: Optional[Dict] = None) -> int:
        """Get patient count"""
        try:
            query = filters or {}
            return await self.db[self.patients_collection].count_documents(query)
        except Exception as e:
            print(f"Get patient count error: {str(e)}")
            return 0
    
    async def get_doctor_count(self, filters: Optional[Dict] = None) -> int:
        """Get doctor count"""
        try:
            query = filters or {}
            return await self.db[self.doctors_collection].count_documents(query)
        except Exception as e:
            print(f"Get doctor count error: {str(e)}")
            return 0
    
    # Utility methods
    async def check_appointment_conflict(self, doctor: str, date: str, time: str, exclude_id: str = None) -> bool:
        """Check if there's a scheduling conflict"""
        try:
            query = {
                "doctor": doctor,
                "date": date,
                "time": time,
                "status": {"$in": ["confirmed", "pending"]}
            }
            
            if exclude_id:
                query["_id"] = {"$ne": ObjectId(exclude_id)}
            
            conflict = await self.db[self.appointments_collection].find_one(query)
            return conflict is not None
            
        except Exception as e:
            print(f"Check appointment conflict error: {str(e)}")
            return True  # Assume conflict on error for safety
    
    async def get_doctor_schedule(self, doctor: str, date: str) -> List[Dict]:
        """Get doctor's schedule for a specific date"""
        try:
            cursor = self.db[self.appointments_collection].find({
                "doctor": doctor,
                "date": date,
                "status": {"$in": ["confirmed", "pending"]}
            }).sort("time", ASCENDING)
            
            appointments = await cursor.to_list(length=None)
            
            for appointment in appointments:
                appointment["_id"] = str(appointment["_id"])
            
            return appointments
            
        except Exception as e:
            print(f"Get doctor schedule error: {str(e)}")
            return []
    
    async def search_appointments(self, search_term: str, limit: int = 50) -> List[Dict]:
        """Search appointments by patient name or doctor"""
        try:
            query = {
                "$or": [
                    {"patient_name": {"$regex": search_term, "$options": "i"}},
                    {"doctor": {"$regex": search_term, "$options": "i"}}
                ]
            }
            
            cursor = self.db[self.appointments_collection].find(query).limit(limit)
            appointments = await cursor.to_list(length=None)
            
            for appointment in appointments:
                appointment["_id"] = str(appointment["_id"])
            
            return appointments
            
        except Exception as e:
            print(f"Search appointments error: {str(e)}")
            return []
    
    async def get_voice_analytics(self, days: int = 30) -> Dict:
        """Get voice interaction analytics"""
        try:
            # Get conversations from last N days
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            total_conversations = await self.db[self.conversations_collection].count_documents({
                "timestamp": {"$gte": cutoff_date}
            })
            
            successful_conversations = await self.db[self.conversations_collection].count_documents({
                "timestamp": {"$gte": cutoff_date},
                "success": True
            })
            
            return {
                "total_conversations": total_conversations,
                "successful_conversations": successful_conversations,
                "success_rate": (successful_conversations / total_conversations * 100) if total_conversations > 0 else 0,
                "period_days": days
            }
            
        except Exception as e:
            print(f"Get voice analytics error: {str(e)}")
            return {}
    
    async def cleanup_old_conversations(self, days_old: int = 30) -> int:
        """Clean up old conversation logs"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = await self.db[self.conversations_collection].delete_many({
                "timestamp": {"$lt": cutoff_date}
            })
            
            return result.deleted_count
            
        except Exception as e:
            print(f"Cleanup conversations error: {str(e)}")
            return 0