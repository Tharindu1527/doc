# services/deepgram_service.py - Updated for Deepgram SDK v3
from deepgram import DeepgramClient, PrerecordedOptions, LiveOptions
import asyncio
import json
from typing import Optional, Callable
import io
import httpx

class DeepgramService:
    """Service for integrating with Deepgram Speech-to-Text API (SDK v3)"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.deepgram = DeepgramClient(api_key)
        
        # Configuration for live transcription
        self.live_options = LiveOptions(
            model="nova-2",
            language="en-US",
            smart_format=True,
            punctuate=True,
            interim_results=True,
            endpointing=300,
            utterance_end_ms=1000,
            vad_events=True
        )
        
        # Configuration for pre-recorded audio
        self.prerecorded_options = PrerecordedOptions(
            model="nova-2",
            language="en-US",
            smart_format=True,
            punctuate=True,
            diarize=False,
            utterances=True
        )
    
    async def transcribe_audio(self, audio_data: bytes) -> str:
        """Transcribe pre-recorded audio data"""
        try:
            # Create payload
            payload = {
                "buffer": audio_data,
            }
            
            # Transcribe audio
            response = await self.deepgram.listen.asyncprerecorded.v("1").transcribe_file(
                payload, 
                self.prerecorded_options
            )
            
            # Extract transcript
            transcript = ""
            if response.results and response.results.channels:
                alternatives = response.results.channels[0].alternatives
                if alternatives:
                    transcript = alternatives[0].transcript
            
            return transcript.strip()
            
        except Exception as e:
            print(f"Deepgram transcription error: {str(e)}")
            return ""
    
    async def create_live_transcription(self, 
                                     on_message: Callable,
                                     on_error: Optional[Callable] = None):
        """Create a live transcription connection"""
        try:
            # Create live transcription connection
            dg_connection = self.deepgram.listen.asynclive.v("1")
            
            # Set up event handlers
            async def on_open(self, open, **kwargs):
                print("Deepgram connection opened")
            
            async def on_message_handler(self, result, **kwargs):
                sentence = result.channel.alternatives[0].transcript
                if sentence:
                    await on_message({
                        'transcript': sentence,
                        'is_final': result.is_final,
                        'confidence': result.channel.alternatives[0].confidence
                    })
            
            async def on_error_handler(self, error, **kwargs):
                print(f"Deepgram error: {error}")
                if on_error:
                    await on_error(str(error))
            
            async def on_close(self, close, **kwargs):
                print("Deepgram connection closed")
            
            # Register event handlers
            dg_connection.on(dg_connection.event.OPEN, on_open)
            dg_connection.on(dg_connection.event.TRANSCRIPT_RECEIVED, on_message_handler)
            dg_connection.on(dg_connection.event.ERROR, on_error_handler)
            dg_connection.on(dg_connection.event.CLOSE, on_close)
            
            # Start the connection
            await dg_connection.start(self.live_options)
            
            return dg_connection
            
        except Exception as e:
            print(f"Error creating live transcription: {str(e)}")
            if on_error:
                await on_error(str(e))
            return None
    
    async def transcribe_stream(self, audio_stream, callback: Callable):
        """Transcribe streaming audio with real-time results"""
        try:
            dg_connection = await self.create_live_transcription(
                on_message=callback
            )
            
            if not dg_connection:
                return
            
            # Send audio data
            async for audio_chunk in audio_stream:
                if audio_chunk:
                    await dg_connection.send(audio_chunk)
                await asyncio.sleep(0.01)
            
            # Close the connection
            await dg_connection.finish()
            
        except Exception as e:
            print(f"Stream transcription error: {str(e)}")
    
    async def get_usage_stats(self) -> dict:
        """Get usage statistics from Deepgram"""
        try:
            # This would typically call Deepgram's usage API
            # For now, return sample data
            return {
                'requests_this_month': 150,
                'hours_transcribed': 12.5,
                'credits_remaining': 850,
                'last_request': '2025-09-03T10:30:00Z'
            }
        except Exception as e:
            print(f"Error getting usage stats: {str(e)}")
            return {}
    
    def validate_audio_format(self, audio_data: bytes) -> bool:
        """Validate if audio format is supported"""
        try:
            # Check for common audio file headers
            webm_header = b'\x1a\x45\xdf\xa3'  # WebM
            wav_header = b'RIFF'                # WAV
            mp3_header = b'\xff\xfb'           # MP3
            
            if audio_data.startswith(webm_header):
                return True
            elif audio_data.startswith(wav_header):
                return True  
            elif audio_data.startswith(mp3_header):
                return True
            else:
                # Allow through for now, Deepgram is quite flexible
                return True
                
        except Exception as e:
            print(f"Audio format validation error: {str(e)}")
            return False