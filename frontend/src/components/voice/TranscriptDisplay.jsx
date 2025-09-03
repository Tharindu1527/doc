// components/voice/TranscriptDisplay.jsx
import React, { useEffect, useRef } from 'react';
import { User, Bot, Loader2 } from 'lucide-react';

const TranscriptDisplay = ({ transcript, aiResponse, isProcessing }) => {
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(scrollToBottom, [transcript, aiResponse, isProcessing]);

  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="bg-gray-50 rounded-lg p-4 min-h-[400px] max-h-[500px] overflow-y-auto">
      <div className="space-y-4">
        {/* Welcome message */}
        {!transcript && !aiResponse && !isProcessing && (
          <div className="text-center py-8">
            <Bot className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Hi! I'm your AI assistant
            </h3>
            <p className="text-gray-600">
              I can help you book, reschedule, or cancel appointments. 
              Just start speaking and I'll assist you!
            </p>
          </div>
        )}

        {/* User transcript */}
        {transcript && (
          <div className="flex items-start space-x-3">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                <User className="h-5 w-5 text-white" />
              </div>
            </div>
            <div className="flex-1 bg-white rounded-lg p-3 shadow-sm">
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-gray-900">You</span>
                <span className="text-xs text-gray-500">
                  {formatTime(Date.now())}
                </span>
              </div>
              <p className="text-gray-800">{transcript}</p>
            </div>
          </div>
        )}

        {/* Processing indicator */}
        {isProcessing && (
          <div className="flex items-start space-x-3">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center">
                <Loader2 className="h-5 w-5 text-white animate-spin" />
              </div>
            </div>
            <div className="flex-1 bg-white rounded-lg p-3 shadow-sm">
              <div className="flex items-center space-x-2">
                <span className="text-sm font-medium text-gray-900">DocTalk AI</span>
                <div className="flex space-x-1">
                  <div className="w-2 h-2 bg-green-500 rounded-full animate-bounce"></div>
                  <div className="w-2 h-2 bg-green-500 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
                  <div className="w-2 h-2 bg-green-500 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                </div>
              </div>
              <p className="text-gray-600 text-sm mt-1">Thinking...</p>
            </div>
          </div>
        )}

        {/* AI response */}
        {aiResponse && (
          <div className="flex items-start space-x-3">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center">
                <Bot className="h-5 w-5 text-white" />
              </div>
            </div>
            <div className="flex-1 bg-white rounded-lg p-3 shadow-sm border-l-4 border-green-500">
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-gray-900">DocTalk AI</span>
                <span className="text-xs text-gray-500">
                  {formatTime(Date.now())}
                </span>
              </div>
              <p className="text-gray-800">{aiResponse}</p>
              <div className="mt-2 flex items-center space-x-2 text-xs text-gray-500">
                <span>Powered by Gemini AI</span>
                <span>•</span>
                <span>ElevenLabs Voice</span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Conversation actions */}
      {(transcript || aiResponse) && (
        <div className="mt-4 pt-4 border-t border-gray-200">
          <div className="flex items-center justify-between">
            <span className="text-xs text-gray-500">
              Conversation in progress
            </span>
            <button
              className="text-xs text-blue-600 hover:text-blue-800 font-medium"
              onClick={() => {
                // Clear conversation
                window.location.reload();
              }}
            >
              Clear Conversation
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default TranscriptDisplay;