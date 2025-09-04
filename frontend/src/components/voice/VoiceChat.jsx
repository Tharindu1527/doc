// components/voice/VoiceChat.jsx - Responsive and Connected Version
import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useApp } from '../../context/AppContext';
import VoiceControls from './VoiceControls';
import TranscriptDisplay from './TranscriptDisplay';
import AudioVisualizer from './AudioVisualizer';
import { Mic, MicOff, Volume2, VolumeX, Wifi, WifiOff, AlertCircle } from 'lucide-react';

const VoiceChat = () => {
  const { voiceState, dispatch } = useApp();
  const [isMuted, setIsMuted] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');
  const [error, setError] = useState(null);
  
  const mediaRecorderRef = useRef(null);
  const audioContextRef = useRef(null);
  const streamRef = useRef(null);
  const wsRef = useRef(null);
  const audioLevelIntervalRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);

  // WebSocket connection setup
  const initializeWebSocket = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = process.env.REACT_APP_WS_HOST || window.location.host.replace(':3000', ':8000');
    const wsUrl = `${protocol}//${host}/ws/voice`;
    
    console.log('Connecting to WebSocket:', wsUrl);
    
    wsRef.current = new WebSocket(wsUrl);
    
    wsRef.current.onopen = () => {
      console.log('✅ WebSocket connected');
      setConnectionStatus('connected');
      setError(null);
      
      // Clear any pending reconnect attempts
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
    };
    
    wsRef.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
      } catch (err) {
        console.error('❌ Failed to parse WebSocket message:', err);
      }
    };
    
    wsRef.current.onerror = (error) => {
      console.error('❌ WebSocket error:', error);
      setConnectionStatus('error');
      setError('Connection error. Please check your network.');
    };
    
    wsRef.current.onclose = (event) => {
      console.log('🔌 WebSocket disconnected:', event.code, event.reason);
      setConnectionStatus('disconnected');
      
      // Auto-reconnect after 3 seconds if not manually closed
      if (event.code !== 1000 && !reconnectTimeoutRef.current) {
        reconnectTimeoutRef.current = setTimeout(() => {
          console.log('🔄 Attempting to reconnect...');
          initializeWebSocket();
        }, 3000);
      }
    };
  }, []);

  // Handle incoming WebSocket messages
  const handleWebSocketMessage = useCallback((data) => {
    console.log('📨 Received message:', data.type);
    
    switch (data.type) {
      case 'connected':
        console.log('🎉 Voice session initialized:', data.session_id);
        break;
        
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
        if (data.audio && data.audio.length > 0) {
          playAudioResponse(data.audio);
        }
        break;
        
      case 'appointment_update':
        // Handle appointment updates from voice commands
        if (data.appointment_result) {
          const result = data.appointment_result;
          if (result.action === 'book_appointment' && result.success) {
            dispatch({
              type: 'ADD_APPOINTMENT',
              payload: result.appointment
            });
          } else if (result.action === 'reschedule_appointment' && result.success) {
            dispatch({
              type: 'UPDATE_APPOINTMENT',
              payload: result.appointment
            });
          }
        }
        break;
        
      case 'error':
        console.error('❌ Server error:', data.message);
        setError(data.message);
        dispatch({
          type: 'UPDATE_VOICE_STATE',
          payload: { isProcessing: false, isRecording: false }
        });
        break;
        
      case 'pong':
        // Keep-alive response
        break;
        
      default:
        console.log('Unknown message type:', data.type);
    }
  }, [dispatch]);

  // Initialize WebSocket on mount
  useEffect(() => {
    initializeWebSocket();
    
    return () => {
      if (wsRef.current) {
        wsRef.current.close(1000, 'Component unmounting');
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      cleanup();
    };
  }, [initializeWebSocket]);

  // Cleanup audio resources
  const cleanup = useCallback(async () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    
    if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
      await audioContextRef.current.close();
      audioContextRef.current = null;
    }
    
    if (audioLevelIntervalRef.current) {
      clearInterval(audioLevelIntervalRef.current);
      audioLevelIntervalRef.current = null;
    }
    
    mediaRecorderRef.current = null;
  }, []);

  const startRecording = async () => {
    try {
      setError(null);
      
      if (connectionStatus !== 'connected') {
        throw new Error('Not connected to server. Please wait for connection.');
      }

      // Request microphone access
      const constraints = {
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 16000,
          channelCount: 1
        }
      };

      streamRef.current = await navigator.mediaDevices.getUserMedia(constraints);

      // Setup audio context for visualization
      audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)({
        sampleRate: 16000
      });
      
      if (audioContextRef.current.state === 'suspended') {
        await audioContextRef.current.resume();
      }
      
      const analyser = audioContextRef.current.createAnalyser();
      analyser.fftSize = 256;
      analyser.smoothingTimeConstant = 0.8;
      
      const source = audioContextRef.current.createMediaStreamSource(streamRef.current);
      source.connect(analyser);

      // Setup MediaRecorder
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus') 
        ? 'audio/webm;codecs=opus' 
        : 'audio/webm';
        
      mediaRecorderRef.current = new MediaRecorder(streamRef.current, {
        mimeType: mimeType,
        audioBitsPerSecond: 16000
      });

      mediaRecorderRef.current.ondataavailable = (event) => {
        if (event.data.size > 0 && wsRef.current?.readyState === WebSocket.OPEN) {
          // Convert blob to array buffer and send to server
          const reader = new FileReader();
          reader.onload = () => {
            const arrayBuffer = reader.result;
            const audioData = Array.from(new Uint8Array(arrayBuffer));
            
            wsRef.current.send(JSON.stringify({
              type: 'audio_data',
              data: audioData,
              timestamp: Date.now()
            }));
          };
          reader.readAsArrayBuffer(event.data);
        }
      };

      // Start recording with 250ms chunks for real-time processing
      mediaRecorderRef.current.start(250);
      
      dispatch({
        type: 'UPDATE_VOICE_STATE',
        payload: { 
          isRecording: true, 
          transcript: '', 
          aiResponse: '',
          isProcessing: false 
        }
      });

      // Start audio level monitoring
      monitorAudioLevel(analyser);
      
      console.log('🎙️ Recording started');

    } catch (error) {
      console.error('❌ Error starting recording:', error);
      
      let errorMessage = 'Error accessing microphone';
      if (error.name === 'NotAllowedError') {
        errorMessage = 'Microphone permission denied. Please allow access and try again.';
      } else if (error.name === 'NotFoundError') {
        errorMessage = 'No microphone found. Please connect a microphone.';
      } else if (error.name === 'NotReadableError') {
        errorMessage = 'Microphone is already in use by another application.';
      }
      
      setError(errorMessage);
      await cleanup();
    }
  };

  const stopRecording = async () => {
    try {
      if (mediaRecorderRef.current?.state === 'recording') {
        mediaRecorderRef.current.stop();
      }
      
      dispatch({
        type: 'UPDATE_VOICE_STATE',
        payload: { isRecording: false, isProcessing: true }
      });

      setAudioLevel(0);
      await cleanup();
      
      console.log('🛑 Recording stopped');
    } catch (error) {
      console.error('❌ Error stopping recording:', error);
    }
  };

  const monitorAudioLevel = useCallback((analyser) => {
    const dataArray = new Uint8Array(analyser.frequencyBinCount);
    
    const updateLevel = () => {
      if (voiceState.isRecording && analyser) {
        analyser.getByteFrequencyData(dataArray);
        const average = dataArray.reduce((a, b) => a + b) / dataArray.length;
        setAudioLevel(average / 255);
      }
    };
    
    audioLevelIntervalRef.current = setInterval(updateLevel, 100);
  }, [voiceState.isRecording]);

  const playAudioResponse = useCallback(async (audioData) => {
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

      audio.onerror = () => {
        dispatch({
          type: 'UPDATE_VOICE_STATE',
          payload: { isPlaying: false }
        });
        URL.revokeObjectURL(audioUrl);
      };

      if (!isMuted) {
        await audio.play();
      } else {
        // If muted, just update the state
        dispatch({
          type: 'UPDATE_VOICE_STATE',
          payload: { isPlaying: false }
        });
        URL.revokeObjectURL(audioUrl);
      }
    } catch (error) {
      console.error('❌ Error playing audio response:', error);
      dispatch({
        type: 'UPDATE_VOICE_STATE',
        payload: { isPlaying: false }
      });
    }
  }, [isMuted, dispatch]);

  const toggleMute = () => {
    setIsMuted(!isMuted);
  };

  const getConnectionStatusColor = () => {
    switch (connectionStatus) {
      case 'connected':
        return 'bg-green-100 text-green-700 border-green-200';
      case 'connecting':
        return 'bg-yellow-100 text-yellow-700 border-yellow-200';
      case 'disconnected':
        return 'bg-red-100 text-red-700 border-red-200';
      case 'error':
        return 'bg-red-100 text-red-700 border-red-200';
      default:
        return 'bg-gray-100 text-gray-700 border-gray-200';
    }
  };

  const getConnectionIcon = () => {
    switch (connectionStatus) {
      case 'connected':
        return <Wifi className="h-4 w-4" />;
      case 'connecting':
        return <div className="animate-spin rounded-full h-4 w-4 border-2 border-yellow-600"></div>;
      default:
        return <WifiOff className="h-4 w-4" />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-4 sm:p-6 lg:p-8">
      <div className="max-w-7xl mx-auto">
        <div className="bg-white rounded-xl shadow-lg overflow-hidden">
          {/* Header - Responsive */}
          <div className="px-4 sm:px-6 lg:px-8 py-4 sm:py-6 border-b border-gray-200">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div>
                <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">Voice Assistant</h1>
                <p className="text-sm sm:text-base text-gray-600 mt-1">
                  Speak naturally to book, reschedule, or cancel appointments
                </p>
              </div>
              
              <div className="flex items-center gap-3">
                {/* Mute Toggle */}
                <button
                  onClick={toggleMute}
                  className={`p-2 sm:p-3 rounded-full transition-colors ${
                    isMuted ? 'bg-red-100 text-red-600 hover:bg-red-200' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                  }`}
                  title={isMuted ? 'Unmute' : 'Mute'}
                >
                  {isMuted ? <VolumeX className="h-5 w-5" /> : <Volume2 className="h-5 w-5" />}
                </button>
                
                {/* Connection Status */}
                <div className={`flex items-center gap-2 px-3 py-2 rounded-full border text-sm font-medium ${getConnectionStatusColor()}`}>
                  {getConnectionIcon()}
                  <span className="hidden sm:inline">
                    {connectionStatus.charAt(0).toUpperCase() + connectionStatus.slice(1)}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Error Banner */}
          {error && (
            <div className="mx-4 sm:mx-6 lg:mx-8 mt-4 p-4 bg-red-50 border border-red-200 rounded-lg">
              <div className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-red-600 flex-shrink-0" />
                <p className="text-red-800 text-sm">{error}</p>
                <button
                  onClick={() => setError(null)}
                  className="ml-auto text-red-600 hover:text-red-800"
                >
                  ×
                </button>
              </div>
            </div>
          )}

          {/* Main Content - Responsive Layout */}
          <div className="p-4 sm:p-6 lg:p-8">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 lg:gap-8">
              {/* Left Column - Audio Controls and Visualizer */}
              <div className="lg:col-span-2 space-y-6">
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
                  disabled={connectionStatus !== 'connected'}
                />
              </div>

              {/* Right Column - Transcript */}
              <div className="lg:col-span-1">
                <div className="sticky top-4">
                  <TranscriptDisplay
                    transcript={voiceState.transcript}
                    aiResponse={voiceState.aiResponse}
                    isProcessing={voiceState.isProcessing}
                  />
                </div>
              </div>
            </div>

            {/* Example Commands - Responsive Grid */}
            <div className="mt-8 p-4 sm:p-6 bg-blue-50 rounded-lg">
              <h3 className="font-semibold text-blue-900 mb-4 text-lg">Example Voice Commands:</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-sm text-blue-800">
                <div className="p-3 bg-white rounded-md shadow-sm">
                  "Book an appointment with Dr. Smith tomorrow at 10 AM"
                </div>
                <div className="p-3 bg-white rounded-md shadow-sm">
                  "Reschedule my appointment to next Tuesday"
                </div>
                <div className="p-3 bg-white rounded-md shadow-sm">
                  "Cancel my appointment with Dr. Johnson"
                </div>
                <div className="p-3 bg-white rounded-md shadow-sm">
                  "What appointments do I have this week?"
                </div>
                <div className="p-3 bg-white rounded-md shadow-sm">
                  "Find available slots with any doctor today"
                </div>
                <div className="p-3 bg-white rounded-md shadow-sm">
                  "Book a check-up for next month"
                </div>
              </div>
            </div>

            {/* Status Information */}
            <div className="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="bg-gray-50 rounded-lg p-4 text-center">
                <div className="text-2xl font-bold text-gray-900">
                  {voiceState.isRecording ? '🎙️' : voiceState.isPlaying ? '🔊' : '⏸️'}
                </div>
                <div className="text-sm text-gray-600 mt-1">
                  {voiceState.isRecording ? 'Listening' : voiceState.isPlaying ? 'Speaking' : 'Ready'}
                </div>
              </div>
              
              <div className="bg-gray-50 rounded-lg p-4 text-center">
                <div className="text-2xl font-bold text-blue-600">
                  {Math.round(audioLevel * 100)}%
                </div>
                <div className="text-sm text-gray-600 mt-1">Audio Level</div>
              </div>
              
              <div className="bg-gray-50 rounded-lg p-4 text-center">
                <div className="text-2xl font-bold text-green-600">
                  {connectionStatus === 'connected' ? '✅' : '❌'}
                </div>
                <div className="text-sm text-gray-600 mt-1">Connection</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default VoiceChat;