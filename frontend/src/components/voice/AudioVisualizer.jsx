// components/voice/AudioVisualizer.jsx
import React, { useEffect, useRef } from 'react';

const AudioVisualizer = ({ isRecording, audioLevel, isPlaying }) => {
  const canvasRef = useRef(null);
  const animationFrameRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;

    const draw = () => {
      // Clear canvas
      ctx.fillStyle = '#f9fafb';
      ctx.fillRect(0, 0, width, height);

      if (isRecording || isPlaying) {
        // Draw animated waveform
        const bars = 40;
        const barWidth = width / bars;
        const maxBarHeight = height * 0.8;

        for (let i = 0; i < bars; i++) {
          let barHeight;
          
          if (isRecording) {
            // Use actual audio level with some randomization for visual appeal
            const baseHeight = audioLevel * maxBarHeight;
            const variation = Math.sin(Date.now() * 0.01 + i * 0.5) * 20;
            barHeight = Math.max(4, baseHeight + variation);
          } else if (isPlaying) {
            // Animated bars for playback
            barHeight = Math.max(4, Math.sin(Date.now() * 0.005 + i * 0.3) * maxBarHeight * 0.7);
          } else {
            barHeight = 4;
          }

          const x = i * barWidth + barWidth * 0.2;
          const y = (height - barHeight) / 2;

          // Gradient color based on state
          let gradient = ctx.createLinearGradient(0, y, 0, y + barHeight);
          if (isRecording) {
            gradient.addColorStop(0, '#ef4444');
            gradient.addColorStop(1, '#dc2626');
          } else if (isPlaying) {
            gradient.addColorStop(0, '#10b981');
            gradient.addColorStop(1, '#059669');
          }

          ctx.fillStyle = gradient;
          ctx.fillRect(x, y, barWidth * 0.6, barHeight);
        }
      } else {
        // Static waveform when idle
        const bars = 40;
        const barWidth = width / bars;
        
        for (let i = 0; i < bars; i++) {
          const barHeight = 4 + Math.random() * 20;
          const x = i * barWidth + barWidth * 0.2;
          const y = (height - barHeight) / 2;

          ctx.fillStyle = '#d1d5db';
          ctx.fillRect(x, y, barWidth * 0.6, barHeight);
        }
      }

      if (isRecording || isPlaying) {
        animationFrameRef.current = requestAnimationFrame(draw);
      }
    };

    draw();

    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [isRecording, isPlaying, audioLevel]);

  const getStatusText = () => {
    if (isRecording) return 'Recording - Speak now';
    if (isPlaying) return 'Playing AI response';
    return 'Ready to listen';
  };

  const getStatusColor = () => {
    if (isRecording) return 'text-red-600';
    if (isPlaying) return 'text-green-600';
    return 'text-gray-600';
  };

  return (
    <div className="bg-white rounded-lg p-6 mb-6 border border-gray-200">
      <div className="text-center mb-4">
        <h3 className="text-lg font-semibold text-gray-900 mb-2">Audio Visualizer</h3>
        <p className={`text-sm font-medium ${getStatusColor()}`}>
          {getStatusText()}
        </p>
      </div>

      <div className="relative">
        <canvas
          ref={canvasRef}
          width={600}
          height={100}
          className="w-full h-24 bg-gray-50 rounded-lg border"
          style={{ maxWidth: '600px', margin: '0 auto', display: 'block' }}
        />
        
        {/* Audio level indicator */}
        {isRecording && (
          <div className="absolute top-2 right-2 bg-red-500 text-white px-2 py-1 rounded-full text-xs">
            Level: {Math.round(audioLevel * 100)}%
          </div>
        )}

        {/* Center pulse effect when active */}
        {(isRecording || isPlaying) && (
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className={`w-4 h-4 rounded-full ${
              isRecording ? 'bg-red-500' : 'bg-green-500'
            } animate-ping opacity-75`}></div>
          </div>
        )}
      </div>

      {/* Technical info */}
      <div className="mt-4 text-center">
        <div className="flex items-center justify-center space-x-4 text-xs text-gray-500">
          <span>🎤 Deepgram STT</span>
          <span>•</span>
          <span>🧠 Gemini AI</span>
          <span>•</span>
          <span>🔊 ElevenLabs TTS</span>
        </div>
      </div>
    </div>
  );
};

export default AudioVisualizer;