import { useState, useCallback, useRef, useEffect } from 'react';
import { audioService } from '../services/audioService';
import { wsService } from '../services/websocket';

export const useVoiceRecording = () => {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [transcript, setTranscript] = useState('');
  const [aiResponse, setAiResponse] = useState('');
  const [isPlaying, setIsPlaying] = useState(false);
  const [error, setError] = useState(null);

  const audioLevelInterval = useRef(null);

  const startRecording = useCallback(async () => {
    try {
      setError(null);
      
      if (!audioService.isSupported()) {
        throw new Error('Voice recording is not supported in this browser');
      }

      await audioService.startRecording((audioData) => {
        // Send audio data via WebSocket
        if (wsService.isConnected()) {
          audioService.blobToArrayBuffer(audioData).then(buffer => {
            wsService.send({
              type: 'audio_data',
              data: Array.from(new Uint8Array(buffer))
            });
          });
        }
      });

      setIsRecording(true);
      
      // Start monitoring audio level
      audioLevelInterval.current = setInterval(() => {
        const level = audioService.getAudioLevel();
        setAudioLevel(level);
      }, 100);

    } catch (err) {
      setError(err.message);
      console.error('Recording start error:', err);
    }
  }, []);

  const stopRecording = useCallback(async () => {
    try {
      setIsRecording(false);
      setIsProcessing(true);
      setAudioLevel(0);

      if (audioLevelInterval.current) {
        clearInterval(audioLevelInterval.current);
      }

      await audioService.stopRecording();
    } catch (err) {
      setError(err.message);
      console.error('Recording stop error:', err);
    }
  }, []);

  const playResponse = useCallback(async (audioData) => {
    try {
      setIsPlaying(true);
      await audioService.playAudio(audioData);
    } catch (err) {
      setError(err.message);
      console.error('Audio playback error:', err);
    } finally {
      setIsPlaying(false);
    }
  }, []);

  // WebSocket message handlers
  useEffect(() => {
    const handleTranscript = (data) => {
      if (data.text) {
        setTranscript(data.text);
      }
    };

    const handleAiResponse = (data) => {
      setIsProcessing(false);
      if (data.text) {
        setAiResponse(data.text);
      }
      if (data.audio) {
        playResponse(new Uint8Array(data.audio));
      }
    };

    const handleError = (data) => {
      setIsProcessing(false);
      setError(data.message || 'An error occurred');
    };

    wsService.on('transcript', handleTranscript);
    wsService.on('ai_response', handleAiResponse);
    wsService.on('error', handleError);

    return () => {
      wsService.off('transcript', handleTranscript);
      wsService.off('ai_response', handleAiResponse);
      wsService.off('error', handleError);
    };
  }, [playResponse]);

  const clearConversation = useCallback(() => {
    setTranscript('');
    setAiResponse('');
    setError(null);
  }, []);

  return {
    isRecording,
    isProcessing,
    audioLevel,
    transcript,
    aiResponse,
    isPlaying,
    error,
    startRecording,
    stopRecording,
    clearConversation
  };
};