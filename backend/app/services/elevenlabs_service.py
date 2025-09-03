# services/elevenlabs_service.py
from elevenlabs import generate, voices, set_api_key, Voice, VoiceSettings
import io
from typing import Optional, List, Dict
import asyncio
import aiohttp

class ElevenLabsService:
    """Service for integrating with ElevenLabs Text-to-Speech API"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        set_api_key(api_key)
        
        # Default voice settings optimized for medical conversations
        self.voice_settings = VoiceSettings(
            stability=0.75,
            similarity_boost=0.85,
            style=0.2,
            use_speaker_boost=True
        )
        
        # Available voices for the medical assistant
        self.medical_voices = {
            'professional_female': 'Rachel',  # Professional, warm female voice
            'professional_male': 'Josh',      # Professional, friendly male voice
            'calm_female': 'Bella',           # Calm, reassuring female voice
            'friendly_male': 'Antoni'         # Friendly, approachable male voice
        }
        
        # Default voice for medical assistant
        self.default_voice = 'Rachel'
        
        # Cache for voice objects
        self._voice_cache = {}
    
    async def generate_speech(self, 
                            text: str, 
                            voice_name: Optional[str] = None,
                            stream: bool = False) -> bytes:
        """Generate speech from text using ElevenLabs API"""
        try:
            # Use default voice if none specified
            voice_name = voice_name or self.default_voice
            
            # Get or create voice object
            voice_obj = await self._get_voice_object(voice_name)
            
            if stream:
                return await self._generate_streaming_speech(text, voice_obj)
            else:
                return await self._generate_standard_speech(text, voice_obj)
                
        except Exception as e:
            print(f"ElevenLabs speech generation error: {str(e)}")
            return b""  # Return empty bytes on error
    
    async def _generate_standard_speech(self, text: str, voice: Voice) -> bytes:
        """Generate speech using standard (non-streaming) method"""
        try:
            # Generate audio
            audio_generator = generate(
                text=text,
                voice=voice,
                model="eleven_turbo_v2",  # Fast model for real-time
                stream=False
            )
            
            # Convert generator to bytes
            audio_data = b""
            for chunk in audio_generator:
                audio_data += chunk
            
            return audio_data
            
        except Exception as e:
            print(f"Standard speech generation error: {str(e)}")
            return b""
    
    async def _generate_streaming_speech(self, text: str, voice: Voice) -> bytes:
        """Generate speech using streaming method for faster response"""
        try:
            # Generate streaming audio
            audio_stream = generate(
                text=text,
                voice=voice,
                model="eleven_turbo_v2",
                stream=True
            )
            
            # Collect streaming chunks
            audio_data = b""
            for chunk in audio_stream:
                audio_data += chunk
            
            return audio_data
            
        except Exception as e:
            print(f"Streaming speech generation error: {str(e)}")
            return b""
    
    async def _get_voice_object(self, voice_name: str) -> Voice:
        """Get or create voice object with caching"""
        if voice_name in self._voice_cache:
            return self._voice_cache[voice_name]
        
        try:
            # Create voice object
            voice_obj = Voice(
                voice_id=await self._get_voice_id(voice_name),
                settings=self.voice_settings
            )
            
            # Cache the voice object
            self._voice_cache[voice_name] = voice_obj
            return voice_obj
            
        except Exception as e:
            print(f"Error creating voice object: {str(e)}")
            # Return default voice as fallback
            return Voice(voice_id="21m00Tcm4TlvDq8ikWAM")  # Rachel's ID
    
    async def _get_voice_id(self, voice_name: str) -> str:
        """Get voice ID from voice name"""
        # Voice ID mappings (these are ElevenLabs voice IDs)
        voice_ids = {
            'Rachel': '21m00Tcm4TlvDq8ikWAM',
            'Josh': '29vD33N1CtxCmqQRPOHJ', 
            'Bella': 'EXAVITQu4vr4xnSDxMaL',
            'Antoni': 'ErXwobaYiN019PkySvjV',
            'Elli': 'MF3mGyEYCl7XYWbV9V6O',
            'Sam': 'yoZ06aMxZJJ28mfd3POQ'
        }
        
        return voice_ids.get(voice_name, voice_ids['Rachel'])
    
    async def get_available_voices(self) -> List[Dict]:
        """Get list of available voices"""
        try:
            voices_list = voices()
            return [
                {
                    'voice_id': voice.voice_id,
                    'name': voice.name,
                    'category': voice.category,
                    'description': getattr(voice, 'description', ''),
                    'preview_url': getattr(voice, 'preview_url', '')
                }
                for voice in voices_list
            ]
        except Exception as e:
            print(f"Error getting voices: {str(e)}")
            return []
    
    def set_voice_settings(self, 
                          stability: float = 0.75,
                          similarity_boost: float = 0.85, 
                          style: float = 0.2,
                          speaker_boost: bool = True):
        """Update voice settings for speech generation"""
        self.voice_settings = VoiceSettings(
            stability=stability,
            similarity_boost=similarity_boost,
            style=style,
            use_speaker_boost=speaker_boost
        )
        
        # Clear cache to use new settings
        self._voice_cache.clear()
    
    async def generate_medical_response(self, text: str, emotion: str = "professional") -> bytes:
        """Generate speech optimized for medical responses"""
        try:
            # Choose voice based on emotion/context
            voice_mapping = {
                'professional': 'Rachel',
                'reassuring': 'Bella',
                'friendly': 'Antoni',
                'authoritative': 'Josh'
            }
            
            voice_name = voice_mapping.get(emotion, 'Rachel')
            
            # Adjust voice settings for medical context
            if emotion == 'reassuring':
                settings = VoiceSettings(
                    stability=0.85,  # More stable for reassurance
                    similarity_boost=0.75,
                    style=0.1,       # Less stylistic variation
                    use_speaker_boost=True
                )
            elif emotion == 'professional':
                settings = VoiceSettings(
                    stability=0.80,
                    similarity_boost=0.80,
                    style=0.15,
                    use_speaker_boost=True
                )
            else:
                settings = self.voice_settings
            
            # Temporarily update settings
            original_settings = self.voice_settings
            self.voice_settings = settings
            
            # Generate speech
            audio_data = await self.generate_speech(text, voice_name)
            
            # Restore original settings
            self.voice_settings = original_settings
            
            return audio_data
            
        except Exception as e:
            print(f"Medical response generation error: {str(e)}")
            return b""
    
    def validate_text_length(self, text: str) -> bool:
        """Validate text length for TTS (ElevenLabs has limits)"""
        # ElevenLabs typically supports up to 2500 characters
        return len(text) <= 2500
    
    def split_long_text(self, text: str, max_length: int = 2000) -> List[str]:
        """Split long text into chunks for TTS processing"""
        if len(text) <= max_length:
            return [text]
        
        chunks = []
        sentences = text.split('. ')
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk + sentence) <= max_length:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    async def generate_long_speech(self, text: str, voice_name: Optional[str] = None) -> bytes:
        """Generate speech for long text by splitting into chunks"""
        try:
            if self.validate_text_length(text):
                return await self.generate_speech(text, voice_name)
            
            # Split text into chunks
            chunks = self.split_long_text(text)
            audio_parts = []
            
            # Generate speech for each chunk
            for chunk in chunks:
                audio_part = await self.generate_speech(chunk, voice_name)
                if audio_part:
                    audio_parts.append(audio_part)
                
                # Small delay between chunks
                await asyncio.sleep(0.1)
            
            # Combine audio parts
            return b"".join(audio_parts)
            
        except Exception as e:
            print(f"Long speech generation error: {str(e)}")
            return b""
    
    async def get_usage_stats(self) -> Dict:
        """Get usage statistics (if available from ElevenLabs API)"""
        try:
            # This would typically call ElevenLabs usage API
            # For now, return sample data
            return {
                'characters_used': 15000,
                'characters_remaining': 35000,
                'requests_this_month': 89,
                'last_request': '2025-09-03T10:30:00Z'
            }
        except Exception as e:
            print(f"Error getting usage stats: {str(e)}")
            return {}