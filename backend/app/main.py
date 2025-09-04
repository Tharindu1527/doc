# app/main.py - Fixed version with proper dependencies and CORS
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import json
import asyncio
from typing import Dict, List, Optional
import os
from datetime import datetime
from dotenv import load_dotenv

from .config.settings import settings, validate_settings
from .services.deepgram_service import DeepgramService
from .services.gemini_service import GeminiService
from .services.elevenlabs_service import ElevenLabsService
from .services.mongodb_service import MongoDBService
from .utils.websocket_manager import ConnectionManager
from .models.appointment import Appointment, AppointmentCreate
from .routes import appointments, voice, doctors, patients
from .utils.logger import setup_logging, get_logger

# Load environment variables
load_dotenv()

# Validate settings on startup
validate_settings()

# Setup logging
setup_logging()
logger = get_logger("app")

app = FastAPI(
    title=settings.app_name,
    description=settings.description,
    version=settings.app_version,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None
)

# CORS middleware - Allow all origins in development
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins if not settings.debug else ["*"],
    allow_credentials=settings.cors_credentials,
    allow_methods=settings.cors_methods,
    allow_headers=settings.cors_headers,
)

# Initialize services
deepgram_service = None
gemini_service = None
elevenlabs_service = None
mongodb_service = None

# WebSocket connection manager
manager = ConnectionManager()

# Dependency to get MongoDB service
async def get_mongodb_service():
    global mongodb_service
    if mongodb_service is None:
        raise HTTPException(status_code=503, detail="Database service not available")
    return mongodb_service

async def get_deepgram_service():
    global deepgram_service
    if deepgram_service is None:
        raise HTTPException(status_code=503, detail="Deepgram service not available")
    return deepgram_service

async def get_gemini_service():
    global gemini_service
    if gemini_service is None:
        raise HTTPException(status_code=503, detail="Gemini service not available")
    return gemini_service

async def get_elevenlabs_service():
    global elevenlabs_service
    if elevenlabs_service is None:
        raise HTTPException(status_code=503, detail="ElevenLabs service not available")
    return elevenlabs_service

# Include routers with dependencies
app.include_router(
    appointments.router, 
    prefix="/api", 
    tags=["appointments"],
    dependencies=[Depends(get_mongodb_service)]
)
app.include_router(
    voice.router, 
    prefix="/api", 
    tags=["voice"],
    dependencies=[
        Depends(get_deepgram_service),
        Depends(get_gemini_service), 
        Depends(get_elevenlabs_service),
        Depends(get_mongodb_service)
    ]
)
app.include_router(
    doctors.router,
    prefix="/api",
    tags=["doctors"],
    dependencies=[Depends(get_mongodb_service)]
)
app.include_router(
    patients.router,
    prefix="/api", 
    tags=["patients"],
    dependencies=[Depends(get_mongodb_service)]
)

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global deepgram_service, gemini_service, elevenlabs_service, mongodb_service
    
    try:
        logger.info("Initializing DocTalk AI services...")
        
        # Initialize MongoDB service
        mongodb_service = MongoDBService(settings.mongodb_connection_string)
        await mongodb_service.connect()
        
        # Initialize AI services
        deepgram_service = DeepgramService(settings.deepgram_api_key)
        gemini_service = GeminiService(settings.gemini_api_key)
        elevenlabs_service = ElevenLabsService(settings.elevenlabs_api_key)
        
        logger.info("✅ DocTalk AI services initialized successfully")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize services: {str(e)}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    if mongodb_service:
        await mongodb_service.disconnect()
    logger.info("👋 DocTalk AI services shut down")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "DocTalk AI is running",
        "version": settings.app_version,
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "deepgram": "connected" if deepgram_service else "disconnected",
            "gemini": "connected" if gemini_service else "disconnected", 
            "elevenlabs": "connected" if elevenlabs_service else "disconnected",
            "mongodb": "connected" if mongodb_service else "disconnected"
        }
    }

@app.get("/api/health")
async def health_check():
    """Detailed health check"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.app_version,
        "services": {}
    }
    
    # Check MongoDB
    try:
        if mongodb_service:
            await mongodb_service.client.admin.command('ping')
            health_status["services"]["mongodb"] = {"status": "healthy"}
        else:
            health_status["services"]["mongodb"] = {"status": "not_initialized"}
    except Exception as e:
        health_status["services"]["mongodb"] = {"status": "unhealthy", "error": str(e)}
    
    # Check other services (basic initialization check)
    health_status["services"]["deepgram"] = {
        "status": "healthy" if deepgram_service else "not_initialized"
    }
    health_status["services"]["gemini"] = {
        "status": "healthy" if gemini_service else "not_initialized"
    }
    health_status["services"]["elevenlabs"] = {
        "status": "healthy" if elevenlabs_service else "not_initialized"
    }
    
    # Overall status
    unhealthy_services = [
        name for name, service in health_status["services"].items() 
        if service["status"] != "healthy"
    ]
    
    if unhealthy_services:
        health_status["status"] = "degraded"
        health_status["unhealthy_services"] = unhealthy_services
    
    return health_status

@app.websocket("/ws/voice")
async def voice_websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time voice processing"""
    await manager.connect(websocket)
    session_id = f"session_{id(websocket)}"
    
    try:
        # Initialize voice processing pipeline
        voice_processor = VoiceProcessor(
            deepgram_service=deepgram_service,
            gemini_service=gemini_service,
            elevenlabs_service=elevenlabs_service,
            mongodb_service=mongodb_service,
            session_id=session_id
        )
        
        # Send connection confirmation
        await websocket.send_text(json.dumps({
            "type": "connected",
            "session_id": session_id,
            "message": "Voice session initialized",
            "timestamp": datetime.utcnow().isoformat()
        }))
        
        while True:
            # Receive data from client
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON format"
                }))
                continue
            
            # Handle different message types
            if message.get("type") == "audio_data":
                await voice_processor.process_audio(
                    audio_data=message.get("data", []),
                    websocket=websocket
                )
            
            elif message.get("type") == "start_session":
                await websocket.send_text(json.dumps({
                    "type": "session_started",
                    "session_id": session_id,
                    "message": "Voice session started"
                }))
            
            elif message.get("type") == "end_session":
                await websocket.send_text(json.dumps({
                    "type": "session_ended",
                    "message": "Voice session terminated"
                }))
                break
                
            elif message.get("type") == "ping":
                await websocket.send_text(json.dumps({
                    "type": "pong",
                    "timestamp": datetime.utcnow().isoformat()
                }))
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info(f"Client disconnected from voice WebSocket: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": f"Server error: {str(e)}"
            }))
        except:
            pass
    finally:
        manager.disconnect(websocket)

class VoiceProcessor:
    """Handles the complete voice processing pipeline"""
    
    def __init__(self, deepgram_service, gemini_service, elevenlabs_service, mongodb_service, session_id):
        self.deepgram = deepgram_service
        self.gemini = gemini_service
        self.elevenlabs = elevenlabs_service
        self.mongodb = mongodb_service
        self.session_id = session_id
        self.conversation_context = []
    
    async def process_audio(self, audio_data: List[int], websocket: WebSocket):
        """Process audio through the complete pipeline"""
        try:
            if not audio_data:
                return
            
            # Step 1: Speech-to-Text with Deepgram
            audio_bytes = bytes(audio_data)
            transcript = await self.deepgram.transcribe_audio(audio_bytes)
            
            if not transcript or not transcript.strip():
                return
            
            # Send transcript to client
            await websocket.send_text(json.dumps({
                "type": "transcript",
                "text": transcript,
                "session_id": self.session_id,
                "timestamp": datetime.utcnow().isoformat()
            }))
            
            # Step 2: Process intent with Gemini
            gemini_response = await self.gemini.process_intent(
                transcript, 
                self.conversation_context
            )
            
            # Step 3: Handle appointment operations if needed
            appointment_result = await self.handle_appointment_action(
                gemini_response.get("action"),
                gemini_response.get("parameters", {})
            )
            
            # Step 4: Generate TTS audio with ElevenLabs
            response_text = gemini_response.get("response_text", "I'm sorry, I didn't understand that.")
            audio_response = await self.elevenlabs.generate_speech(response_text)
            
            # Send AI response and audio to client
            await websocket.send_text(json.dumps({
                "type": "ai_response",
                "text": response_text,
                "audio": list(audio_response) if audio_response else [],
                "appointment_result": appointment_result,
                "session_id": self.session_id,
                "confidence": gemini_response.get("confidence", 0.0),
                "timestamp": datetime.utcnow().isoformat()
            }))
            
            # Update conversation context
            self.conversation_context.extend([
                {"role": "user", "content": transcript},
                {"role": "assistant", "content": response_text}
            ])
            
            # Keep context manageable (last 10 exchanges)
            if len(self.conversation_context) > 20:
                self.conversation_context = self.conversation_context[-20:]
                
            # Log conversation
            await self.mongodb.log_conversation({
                "session_id": self.session_id,
                "user_input": transcript,
                "ai_response": response_text,
                "action_taken": gemini_response.get("action"),
                "parameters": gemini_response.get("parameters"),
                "success": True,
                "timestamp": datetime.utcnow()
            })
                
        except Exception as e:
            logger.error(f"Voice processing error: {str(e)}")
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": f"Processing error: {str(e)}",
                "session_id": self.session_id
            }))
    
    async def handle_appointment_action(self, action: str, parameters: Dict):
        """Handle appointment-related actions from voice commands"""
        if not action or action == "none":
            return None
            
        try:
            if action == "book_appointment":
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
                conflict = await self.mongodb.check_appointment_conflict(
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
                result = await self.mongodb.create_appointment(appointment)
                return {
                    "success": True,
                    "action": "book_appointment", 
                    "appointment": result,
                    "message": "Appointment booked successfully"
                }
                
            elif action == "reschedule_appointment":
                appointment_id = parameters.get("appointment_id")
                new_date = parameters.get("new_date")
                new_time = parameters.get("new_time")
                
                if not appointment_id:
                    return {
                        "success": False,
                        "action": "reschedule_appointment",
                        "error": "Appointment ID required for rescheduling"
                    }
                
                update_data = {}
                if new_date:
                    update_data["date"] = new_date
                if new_time:
                    update_data["time"] = new_time
                    
                result = await self.mongodb.update_appointment(appointment_id, update_data)
                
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
                appointment_id = parameters.get("appointment_id")
                
                if not appointment_id:
                    return {
                        "success": False,
                        "action": "cancel_appointment",
                        "error": "Appointment ID required for cancellation"
                    }
                
                result = await self.mongodb.update_appointment(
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
            logger.error(f"Appointment action error: {str(e)}")
            return {
                "success": False,
                "action": action,
                "error": str(e)
            }

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"message": "Endpoint not found", "status": "error"}
    )

@app.exception_handler(500)
async def server_error_handler(request, exc):
    logger.error(f"Internal server error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"message": "Internal server error", "status": "error"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower()
    )