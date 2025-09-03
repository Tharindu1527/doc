# app/main.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import json
import asyncio
from typing import Dict, List
import os
from dotenv import load_dotenv

from .services.deepgram_service import DeepgramService
from .services.gemini_service import GeminiService
from .services.elevenlabs_service import ElevenLabsService
from .services.mongodb_service import MongoDBService
from .utils.websocket_manager import ConnectionManager
from .models.appointment import Appointment, AppointmentCreate
from .routes import appointments, voice

load_dotenv()

app = FastAPI(
    title="DocTalk AI",
    description="Real-time GP Booking Voice Agent",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
deepgram_service = DeepgramService(api_key=os.getenv("DEEPGRAM_API_KEY"))
gemini_service = GeminiService(api_key=os.getenv("GEMINI_API_KEY"))
elevenlabs_service = ElevenLabsService(api_key=os.getenv("ELEVENLABS_API_KEY"))
mongodb_service = MongoDBService(connection_string=os.getenv("MONGODB_CONNECTION_STRING"))

# WebSocket connection manager
manager = ConnectionManager()

# Include routers
app.include_router(appointments.router, prefix="/api", tags=["appointments"])
app.include_router(voice.router, prefix="/api", tags=["voice"])

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    await mongodb_service.connect()
    print("✅ DocTalk AI services initialized successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    await mongodb_service.disconnect()
    print("👋 DocTalk AI services shut down")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "DocTalk AI is running",
        "version": "1.0.0",
        "status": "healthy",
        "services": {
            "deepgram": "connected",
            "gemini": "connected",
            "elevenlabs": "connected",
            "mongodb": "connected"
        }
    }

@app.websocket("/ws/voice")
async def voice_websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time voice processing"""
    await manager.connect(websocket)
    
    try:
        # Initialize voice processing pipeline
        voice_processor = VoiceProcessor(
            deepgram_service=deepgram_service,
            gemini_service=gemini_service,
            elevenlabs_service=elevenlabs_service,
            mongodb_service=mongodb_service
        )
        
        while True:
            # Receive audio data or commands from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message["type"] == "audio_data":
                # Process audio data through the pipeline
                await voice_processor.process_audio(
                    audio_data=message["data"],
                    websocket=websocket
                )
            
            elif message["type"] == "start_session":
                await websocket.send_text(json.dumps({
                    "type": "session_started",
                    "message": "Voice session initialized"
                }))
            
            elif message["type"] == "end_session":
                await websocket.send_text(json.dumps({
                    "type": "session_ended",
                    "message": "Voice session terminated"
                }))
                break
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("Client disconnected from voice WebSocket")
    except Exception as e:
        print(f"WebSocket error: {str(e)}")
        await websocket.send_text(json.dumps({
            "type": "error",
            "message": str(e)
        }))
    finally:
        manager.disconnect(websocket)

class VoiceProcessor:
    """Handles the complete voice processing pipeline"""
    
    def __init__(self, deepgram_service, gemini_service, elevenlabs_service, mongodb_service):
        self.deepgram = deepgram_service
        self.gemini = gemini_service
        self.elevenlabs = elevenlabs_service
        self.mongodb = mongodb_service
        self.conversation_context = []
    
    async def process_audio(self, audio_data: List[int], websocket: WebSocket):
        """Process audio through the complete pipeline"""
        try:
            # Step 1: Speech-to-Text with Deepgram
            transcript = await self.deepgram.transcribe_audio(bytes(audio_data))
            
            if not transcript.strip():
                return
            
            # Send transcript to client
            await websocket.send_text(json.dumps({
                "type": "transcript",
                "text": transcript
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
            audio_response = await self.elevenlabs.generate_speech(
                gemini_response["response_text"]
            )
            
            # Send AI response and audio to client
            await websocket.send_text(json.dumps({
                "type": "ai_response",
                "text": gemini_response["response_text"],
                "audio": list(audio_response),
                "appointment_result": appointment_result
            }))
            
            # Update conversation context
            self.conversation_context.extend([
                {"role": "user", "content": transcript},
                {"role": "assistant", "content": gemini_response["response_text"]}
            ])
            
            # Keep context manageable (last 10 exchanges)
            if len(self.conversation_context) > 20:
                self.conversation_context = self.conversation_context[-20:]
                
        except Exception as e:
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": f"Processing error: {str(e)}"
            }))
    
    async def handle_appointment_action(self, action: str, parameters: Dict):
        """Handle appointment-related actions"""
        if not action or action == "none":
            return None
            
        try:
            if action == "book_appointment":
                appointment = AppointmentCreate(
                    patient_name=parameters.get("patient_name"),
                    doctor=parameters.get("doctor"),
                    date=parameters.get("date"),
                    time=parameters.get("time"),
                    type=parameters.get("type", "consultation")
                )
                result = await self.mongodb.create_appointment(appointment)
                return {"action": "create", "appointment": result}
                
            elif action == "reschedule_appointment":
                appointment_id = parameters.get("appointment_id")
                new_date = parameters.get("new_date")
                new_time = parameters.get("new_time")
                
                result = await self.mongodb.update_appointment(
                    appointment_id, 
                    {"date": new_date, "time": new_time}
                )
                return {"action": "update", "appointment": result}
                
            elif action == "cancel_appointment":
                appointment_id = parameters.get("appointment_id")
                result = await self.mongodb.update_appointment(
                    appointment_id, 
                    {"status": "cancelled"}
                )
                return {"action": "update", "appointment": result}
                
        except Exception as e:
            print(f"Appointment action error: {str(e)}")
            return {"error": str(e)}
        
        return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )