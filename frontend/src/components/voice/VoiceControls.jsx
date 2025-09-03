// components/voice/VoiceControls.jsx
import React from 'react';
import { Mic, MicOff, Loader2 } from 'lucide-react';

const VoiceControls = ({ 
  isRecording, 
  isProcessing, 
  onStartRecording, 
  onStopRecording 
}) => {
  const handleClick = () => {
    if (isRecording) {
      onStopRecording();
    } else {
      onStartRecording();
    }
  };

  const getButtonState = () => {
    if (isProcessing) {
      return {
        className: 'bg-yellow-500 hover:bg-yellow-600 cursor-wait',
        icon: <Loader2 className="h-8 w-8 animate-spin text-white" />,
        text: 'Processing...',
        disabled: true
      };
    } else if (isRecording) {
      return {
        className: 'bg-red-500 hover:bg-red-600 animate-pulse',
        icon: <MicOff className="h-8 w-8 text-white" />,
        text: 'Stop Recording',
        disabled: false
      };
    } else {
      return {
        className: 'bg-blue-500 hover:bg-blue-600',
        icon: <Mic className="h-8 w-8 text-white" />,
        text: 'Start Recording',
        disabled: false
      };
    }
  };

  const buttonState = getButtonState();

  return (
    <div className="flex flex-col items-center space-y-4 py-8">
      {/* Main recording button */}
      <button
        onClick={handleClick}
        disabled={buttonState.disabled}
        className={`
          w-24 h-24 rounded-full shadow-lg transition-all duration-200 transform hover:scale-105 active:scale-95
          ${buttonState.className}
          ${buttonState.disabled ? 'opacity-70' : ''}
        `}
      >
        {buttonState.icon}
      </button>

      {/* Status text */}
      <div className="text-center">
        <p className="text-lg font-semibold text-gray-900 mb-1">
          {buttonState.text}
        </p>
        
        {isRecording && (
          <p className="text-sm text-gray-600">
            Listening... Speak clearly into your microphone
          </p>
        )}
        
        {isProcessing && (
          <p className="text-sm text-gray-600">
            Processing your request with Gemini AI...
          </p>
        )}
        
        {!isRecording && !isProcessing && (
          <p className="text-sm text-gray-600">
            Click to start voice conversation
          </p>
        )}
      </div>

      {/* Recording indicator */}
      {isRecording && (
        <div className="flex items-center space-x-2 bg-red-50 px-4 py-2 rounded-full">
          <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse"></div>
          <span className="text-sm font-medium text-red-700">Recording</span>
        </div>
      )}

      {/* Processing indicator */}
      {isProcessing && (
        <div className="flex items-center space-x-2 bg-yellow-50 px-4 py-2 rounded-full">
          <div className="w-3 h-3 bg-yellow-500 rounded-full animate-bounce"></div>
          <span className="text-sm font-medium text-yellow-700">AI Processing</span>
        </div>
      )}

      {/* Tips */}
      <div className="text-center max-w-md">
        <div className="text-xs text-gray-500 space-y-1">
          <p>💡 <strong>Tip:</strong> Speak naturally and clearly</p>
          <p>🎯 <strong>Best results:</strong> State your request directly</p>
          <p>⚡ <strong>Real-time:</strong> Powered by Deepgram + Gemini + ElevenLabs</p>
        </div>
      </div>
    </div>
  );
};

export default VoiceControls;