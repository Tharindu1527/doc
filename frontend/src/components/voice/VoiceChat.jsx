// components/voice/VoiceChat.jsx
import React, { useState, useRef, useEffect } from 'react';
import { useApp } from '../../context/AppContext';
import VoiceControls from './VoiceControls';
import TranscriptDisplay from './TranscriptDisplay';
import AudioVisualizer from './AudioVisualizer';
import { Mic, MicOff, Volume2, VolumeX } from 'lucide-react';

const VoiceChat = () => {
  const { voiceState, dispatch } = useApp();
  const [isMuted, setIsMuted] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const mediaRecorderRef = useRef(null);
  const audioContextRef = useRef(null);
  const streamRef = useRef(null);
  const wsRef = useRef(null);

  // Initialize WebSocket connection
  useEffect(() => {
    const initializeWebSocket = () => {
      // Replace with your backend WebSocket URL
      const wsUrl = 'ws://localhost:8000/ws/voice';
      wsRef.current = new WebSocket(wsUrl);
      
      wsRef.current.onopen = () => {
        console.log('WebSocket connected');
      };
      
      wsRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        switch (data.type) {
          case 'transcript':
            dispatch({
              type: 'UPDATE_VOICE_STATE',
              payload: { transcript: data.text }
            });
            break;
          case 'ai_response':
            dispatch({
              type: 'UPDATE_VOICE_STATE',
              payload: { 
                aiResponse: data.text,
                isProcessing: false
              }
            });
            // Play AI response audio if available
            if (data.audio) {
              playAudioResponse(data.audio);
            }
            break;
          case 'appointment_update':
            // Handle appointment updates from voice commands
            if (data.appointment) {
              dispatch({
                type: data.action === 'create' ? 'ADD_APPOINTMENT' : 'UPDATE_APPOINTMENT',
                payload: data.appointment
              });
            }
            break;
        }
      };
      
      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
      
      wsRef.current.onclose = () => {
        console.log('WebSocket disconnected');
        // Attempt to reconnect after 3 seconds
        setTimeout(initializeWebSocket, 3000);
      };
    };

    initializeWebSocket();

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [dispatch]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      // Setup audio context for visualization
      audioContextRef.current = new AudioContext();
      const analyser = audioContextRef.current.createAnalyser();
      const source = audioContextRef.current.createMediaStreamSource(stream);
      source.connect(analyser);

      // Setup MediaRecorder for Deepgram streaming
      mediaRecorderRef.current = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus'
      });

      mediaRecorderRef.current.ondataavailable = (event) => {
        if (event.data.size > 0 && wsRef.current?.readyState === WebSocket.OPEN) {
          // Send audio data to backend for Deepgram processing
          wsRef.current.send(JSON.stringify({
            type: 'audio_data',
            data: Array.from(new Uint8Array(event.data))
          }));
        }
      };

      // Start recording with 100ms intervals for real-time streaming
      mediaRecorderRef.current.start(100);
      
      dispatch({
        type: 'UPDATE_VOICE_STATE',
        payload: { isRecording: true, transcript: '', aiResponse: '' }
      });

      // Start audio level monitoring
      monitorAudioLevel(analyser);

    } catch (error) {
      console.error('Error starting recording:', error);
      alert('Error accessing microphone. Please check permissions.');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current?.state === 'recording') {
      mediaRecorderRef.current.stop();
    }
    
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
    }
    
    if (audioContextRef.current) {
      audioContextRef.current.close();
    }

    dispatch({
      type: 'UPDATE_VOICE_STATE',
      payload: { isRecording: false, isProcessing: true }
    });

    setAudioLevel(0);
  };

  const monitorAudioLevel = (analyser) => {
    const dataArray = new Uint8Array(analyser.frequencyBinCount);
    
    const updateLevel = () => {
      if (voiceState.isRecording) {
        analyser.getByteFrequencyData(dataArray);
        const average = dataArray.reduce((a, b) => a + b) / dataArray.length;
        setAudioLevel(average / 255);
        requestAnimationFrame(updateLevel);
      }
    };
    
    updateLevel();
  };

  const playAudioResponse = async (audioData) => {
    try {
      dispatch({
        type: 'UPDATE_VOICE_STATE',
        payload: { isPlaying: true }
      });

      const audioBlob = new Blob([new Uint8Array(audioData)], { type: 'audio/mpeg' });
      const audioUrl = URL.createObjectURL(audioBlob);
      const audio = new Audio(audioUrl);
      
      audio.onended = () => {
        dispatch({
          type: 'UPDATE_VOICE_STATE',
          payload: { isPlaying: false }
        });
        URL.revokeObjectURL(audioUrl);
      };

      if (!isMuted) {
        await audio.play();
      }
    } catch (error) {
      console.error('Error playing audio response:', error);
      dispatch({
        type: 'UPDATE_VOICE_STATE',
        payload: { isPlaying: false }
      });
    }
  };

  const toggleMute = () => {
    setIsMuted(!isMuted);
  };

  return (
    <div className="max-w-4xl mx-auto">
      <div className="bg-white rounded-lg shadow-lg p-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Voice Assistant</h2>
            <p className="text-gray-600">Speak naturally to book, reschedule, or cancel appointments</p>
          </div>
          
          <div className="flex items-center space-x-2">
            <button
              onClick={toggleMute}
              className={`p-2 rounded-full ${isMuted ? 'bg-red-100 text-red-600' : 'bg-gray-100 text-gray-600'} hover:bg-opacity-80`}
            >
              {isMuted ? <VolumeX className="h-5 w-5" /> : <Volume2 className="h-5 w-5" />}
            </button>
            
            <div className={`flex items-center space-x-2 px-3 py-1 rounded-full ${
              wsRef.current?.readyState === WebSocket.OPEN 
                ? 'bg-green-100 text-green-700' 
                : 'bg-red-100 text-red-700'
            }`}>
              <div className={`w-2 h-2 rounded-full ${
                wsRef.current?.readyState === WebSocket.OPEN 
                  ? 'bg-green-500 animate-pulse' 
                  : 'bg-red-500'
              }`}></div>
              <span className="text-sm font-medium">
                {wsRef.current?.readyState === WebSocket.OPEN ? 'Connected' : 'Disconnected'}
              </span>
            </div>
          </div>
        </div>

        {/* Audio Visualizer */}
        <AudioVisualizer 
          isRecording={voiceState.isRecording}
          audioLevel={audioLevel}
          isPlaying={voiceState.isPlaying}
        />

        {/* Voice Controls */}
        <VoiceControls
          isRecording={voiceState.isRecording}
          isProcessing={voiceState.isProcessing}
          onStartRecording={startRecording}
          onStopRecording={stopRecording}
        />

        {/* Transcript Display */}
        <TranscriptDisplay
          transcript={voiceState.transcript}
          aiResponse={voiceState.aiResponse}
          isProcessing={voiceState.isProcessing}
        />

        {/* Example Commands */}
        <div className="mt-8 p-4 bg-blue-50 rounded-lg">
          <h3 className="font-semibold text-blue-900 mb-2">Example Voice Commands:</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm text-blue-800">
            <div>"Book an appointment with Dr. Smith tomorrow at 10 AM"</div>
            <div>"Reschedule my appointment to next Tuesday"</div>
            <div>"Cancel my appointment with Dr. Johnson"</div>
            <div>"What appointments do I have this week?"</div>
            <div>"Find available slots with any doctor today"</div>
            <div>"Book a check-up for next month"</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default VoiceChat;