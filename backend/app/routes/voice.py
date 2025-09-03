# routes/voice.py
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from typing import Optional, Dict, Any
import json
import asyncio
from datetime import datetime

from ..models.appointment import AppointmentCreate
from ..services.deepgram_service import DeepgramService
from ..services.gemini_service import GeminiService  
from ..services.elevenlabs_service import ElevenLabsService
from ..services.mongodb_service import MongoDBService

router = APIRouter()

# Dependency injection for services
async def get_deepgram_service():
    # This should return the Deepgram service instance
    pass

async def get_gemini_service():
    # This should return the Gemini service instance
    pass

async def get_elevenlabs_service():
    # This should return the ElevenLabs service instance
    pass

async def get_mongodb_service():
    # This should return the MongoDB service instance
    pass

@router.post("/voice/transcribe")
async def transcribe_audio(
    audio_file: UploadFile = File(...),
    deepgram: DeepgramService = Depends(get_deepgram_service)
):
    """Transcribe uploaded audio file"""
    try:
        # Validate file type
        if not audio_file.content_type or not audio_file.content_type.startswith('audio/'):
            raise HTTPException(status_code=400, detail="Invalid audio file format")
        
        # Read audio data
        audio_data = await audio_file.read()
        
        # Validate audio format
        if not deepgram.validate_audio_format(audio_data):
            raise HTTPException(status_code=400, detail="Unsupported audio format")
        
        # Transcribe audio
        transcript = await deepgram.transcribe_audio(audio_data)
        
        if not transcript:
            return {
                "success": False,
                "message": "No speech detected in audio",
                "transcript": ""
            }
        
        return {
            "success": True,
            "message": "Audio transcribed successfully",
            "transcript": transcript,
            "audio_duration": len(audio_data) / 16000,  # Estimate duration
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

@router.post("/voice/process")
async def process_voice_command(
    request_data: Dict[str, Any],
    gemini: GeminiService = Depends(get_gemini_service),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Process voice command with intent recognition"""
    try:
        transcript = request_data.get("transcript", "").strip()
        conversation_context = request_data.get("context", [])
        
        if not transcript:
            raise HTTPException(status_code=400, detail="No transcript provided")
        
        # Process with Gemini AI
        gemini_response = await gemini.process_intent(transcript, conversation_context)
        
        # Handle appointment actions
        appointment_result = None
        if gemini_response.get("action") and gemini_response["action"] != "none":
            appointment_result = await handle_appointment_action(
                gemini_response["action"],
                gemini_response.get("parameters", {}),
                mongodb
            )
        
        # Log conversation
        conversation_log = {
            "session_id": request_data.get("session_id"),
            "user_input": transcript,
            "ai_response": gemini_response.get("response_text"),
            "action_taken": gemini_response.get("action"),
            "parameters": gemini_response.get("parameters"),
            "success": appointment_result.get("success", True) if appointment_result else True,
            "timestamp": datetime.utcnow()
        }
        
        await mongodb.log_conversation(conversation_log)
        
        return {
            "success": True,
            "transcript": transcript,
            "response_text": gemini_response["response_text"],
            "action": gemini_response.get("action"),
            "parameters": gemini_response.get("parameters"),
            "confidence": gemini_response.get("confidence", 0.0),
            "appointment_result": appointment_result,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Voice processing failed: {str(e)}")

@router.post("/voice/synthesize")
async def synthesize_speech(
    request_data: Dict[str, Any],
    elevenlabs: ElevenLabsService = Depends(get_elevenlabs_service)
):
    """Convert text to speech"""
    try:
        text = request_data.get("text", "").strip()
        voice_name = request_data.get("voice", "Rachel")
        emotion = request_data.get("emotion", "professional")
        
        if not text:
            raise HTTPException(status_code=400, detail="No text provided")
        
        # Validate text length
        if not elevenlabs.validate_text_length(text):
            # Split long text if needed
            audio_data = await elevenlabs.generate_long_speech(text, voice_name)
        else:
            # Generate speech with medical context
            audio_data = await elevenlabs.generate_medical_response(text, emotion)
        
        if not audio_data:
            raise HTTPException(status_code=500, detail="Failed to generate speech")
        
        return {
            "success": True,
            "message": "Speech generated successfully",
            "audio_data": list(audio_data),  # Convert bytes to list for JSON serialization
            "text_length": len(text),
            "voice_used": voice_name,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Speech synthesis failed: {str(e)}")

@router.post("/voice/complete-pipeline")
async def complete_voice_pipeline(
    audio_file: UploadFile = File(...),
    context: Optional[str] = None,
    session_id: Optional[str] = None,
    deepgram: DeepgramService = Depends(get_deepgram_service),
    gemini: GeminiService = Depends(get_gemini_service),
    elevenlabs: ElevenLabsService = Depends(get_elevenlabs_service),
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Complete voice processing pipeline: STT -> Intent -> TTS"""
    try:
        # Step 1: Transcribe audio
        audio_data = await audio_file.read()
        transcript = await deepgram.transcribe_audio(audio_data)
        
        if not transcript:
            return {
                "success": False,
                "message": "No speech detected",
                "transcript": "",
                "response_text": "I didn't hear anything. Could you please repeat?",
                "audio_data": []
            }
        
        # Step 2: Process intent
        conversation_context = json.loads(context) if context else []
        gemini_response = await gemini.process_intent(transcript, conversation_context)
        
        # Step 3: Handle appointments
        appointment_result = None
        if gemini_response.get("action") and gemini_response["action"] != "none":
            appointment_result = await handle_appointment_action(
                gemini_response["action"],
                gemini_response.get("parameters", {}),
                mongodb
            )
        
        # Step 4: Generate speech response
        response_text = gemini_response["response_text"]
        audio_response = await elevenlabs.generate_medical_response(
            response_text, 
            "professional"
        )
        
        # Step 5: Log conversation
        conversation_log = {
            "session_id": session_id,
            "user_input": transcript,
            "ai_response": response_text,
            "action_taken": gemini_response.get("action"),
            "parameters": gemini_response.get("parameters"),
            "success": appointment_result.get("success", True) if appointment_result else True,
            "timestamp": datetime.utcnow()
        }
        
        await mongodb.log_conversation(conversation_log)
        
        return {
            "success": True,
            "transcript": transcript,
            "response_text": response_text,
            "audio_data": list(audio_response) if audio_response else [],
            "action": gemini_response.get("action"),
            "parameters": gemini_response.get("parameters"),
            "confidence": gemini_response.get("confidence", 0.0),
            "appointment_result": appointment_result,
            "processing_time": "Real-time",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Voice pipeline failed: {str(e)}")

@router.get("/voice/conversation-history/{session_id}")
async def get_conversation_history(
    session_id: str,
    limit: int = 50,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get conversation history for a session"""
    try:
        # Get conversation logs
        conversations = await mongodb.get_conversation_logs(
            session_id=session_id,
            limit=limit
        )
        
        return {
            "success": True,
            "session_id": session_id,
            "conversations": conversations,
            "total_exchanges": len(conversations)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/voice/conversation-history/{session_id}")
async def clear_conversation_history(
    session_id: str,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Clear conversation history for a session"""
    try:
        deleted_count = await mongodb.clear_conversation_logs(session_id)
        
        return {
            "success": True,
            "message": f"Cleared {deleted_count} conversation records",
            "session_id": session_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/voice/analytics")
async def get_voice_analytics(
    days: int = 30,
    mongodb: MongoDBService = Depends(get_mongodb_service)
):
    """Get voice interaction analytics"""
    try:
        # Get analytics data
        analytics = await mongodb.get_voice_analytics(days)
        
        return {
            "success": True,
            "period_days": days,
            "analytics": analytics,
            "generated_at": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/voice/test-connection")
async def test_voice_services(
    deepgram: DeepgramService = Depends(get_deepgram_service),
    gemini: GeminiService = Depends(get_gemini_service),
    elevenlabs: ElevenLabsService = Depends(get_elevenlabs_service)
):
    """Test connection to all voice processing services"""
    try:
        results = {}
        
        # Test Deepgram
        try:
            # Use a small test audio buffer
            test_audio = b'\x00' * 1000  # Silent audio for testing
            await deepgram.transcribe_audio(test_audio)
            results["deepgram"] = {"status": "connected", "error": None}
        except Exception as e:
            results["deepgram"] = {"status": "error", "error": str(e)}
        
        # Test Gemini
        try:
            test_response = await gemini.process_intent("Hello, test connection")
            results["gemini"] = {"status": "connected", "error": None}
        except Exception as e:
            results["gemini"] = {"status": "error", "error": str(e)}
        
        # Test ElevenLabs
        try:
            test_audio = await elevenlabs.generate_speech("Test connection")
            results["elevenlabs"] = {"status": "connected", "error": None}
        except Exception as e:
            results["elevenlabs"] = {"status": "error", "error": str(e)}
        
        # Overall status
        all_connected = all(service["status"] == "connected" for service in results.values())
        
        return {
            "success": all_connected,
            "message": "All services connected" if all_connected else "Some services have issues",
            "services": results,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Helper function for handling appointment actions
async def handle_appointment_action(action: str, parameters: Dict, mongodb: MongoDBService) -> Dict:
    """Handle appointment-related actions from voice commands"""
    try:
        if action == "book_appointment":
            # Create new appointment
            appointment = AppointmentCreate(
                patient_name=parameters.get("patient_name", "Voice User"),
                doctor=parameters.get("doctor", "Dr. Smith"),
                date=parameters.get("date"),
                time=parameters.get("time"),
                type=parameters.get("type", "consultation"),
                patient_phone=parameters.get("patient_phone"),
                patient_email=parameters.get("patient_email")
            )
            
            # Check for conflicts
            conflict = await mongodb.check_appointment_conflict(
                doctor=appointment.doctor,
                date=appointment.date,
                time=appointment.time
            )
            
            if conflict:
                return {
                    "success": False,
                    "action": "book_appointment",
                    "error": "Time slot already booked",
                    "message": "The requested time slot is not available"
                }
            
            # Create appointment
            result = await mongodb.create_appointment(appointment)
            return {
                "success": True,
                "action": "book_appointment", 
                "appointment": result,
                "message": "Appointment booked successfully"
            }
            
        elif action == "reschedule_appointment":
            # Reschedule existing appointment
            appointment_id = parameters.get("appointment_id")
            new_date = parameters.get("new_date")
            new_time = parameters.get("new_time")
            
            if not appointment_id:
                return {
                    "success": False,
                    "action": "reschedule_appointment",
                    "error": "Appointment ID required for rescheduling"
                }
            
            # Check for conflicts
            appointment = await mongodb.get_appointment(appointment_id)
            if appointment:
                conflict = await mongodb.check_appointment_conflict(
                    doctor=appointment["doctor"],
                    date=new_date or appointment["date"],
                    time=new_time or appointment["time"],
                    exclude_id=appointment_id
                )
                
                if conflict:
                    return {
                        "success": False,
                        "action": "reschedule_appointment",
                        "error": "Time slot already booked"
                    }
            
            # Update appointment
            update_data = {}
            if new_date:
                update_data["date"] = new_date
            if new_time:
                update_data["time"] = new_time
                
            result = await mongodb.update_appointment(appointment_id, update_data)
            
            if result:
                return {
                    "success": True,
                    "action": "reschedule_appointment",
                    "appointment": result,
                    "message": "Appointment rescheduled successfully"
                }
            else:
                return {
                    "success": False,
                    "action": "reschedule_appointment", 
                    "error": "Appointment not found"
                }
                
        elif action == "cancel_appointment":
            # Cancel appointment
            appointment_id = parameters.get("appointment_id")
            
            if not appointment_id:
                return {
                    "success": False,
                    "action": "cancel_appointment",
                    "error": "Appointment ID required for cancellation"
                }
            
            result = await mongodb.update_appointment(
                appointment_id,
                {"status": "cancelled", "cancelled_at": datetime.utcnow()}
            )
            
            if result:
                return {
                    "success": True,
                    "action": "cancel_appointment",
                    "appointment": result,
                    "message": "Appointment cancelled successfully"
                }
            else:
                return {
                    "success": False,
                    "action": "cancel_appointment",
                    "error": "Appointment not found"
                }
        
        return {
            "success": False,
            "action": action,
            "error": f"Unknown action: {action}"
        }
        
    except Exception as e:
        return {
            "success": False,
            "action": action,
            "error": str(e)
        }