// services/websocket.js
class WebSocketService {
  constructor() {
    this.ws = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectInterval = 3000;
    this.listeners = new Map();
    this.connectionState = 'CLOSED';
    this.pingInterval = null;
    this.pongTimeout = null;
    this.messageQueue = [];
    this.isReconnecting = false;
  }

  /**
   * Connect to WebSocket server
   * @param {string} url - WebSocket URL
   */
  connect(url = 'ws://localhost:8000/ws/voice') {
    try {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        console.log('⚠️ WebSocket already connected');
        return;
      }

      this.connectionState = 'CONNECTING';
      this.ws = new WebSocket(url);
      
      this.ws.onopen = () => {
        console.log('✅ WebSocket connected to DocTalk AI');
        this.connectionState = 'OPEN';
        this.reconnectAttempts = 0;
        this.isReconnecting = false;
        this.startPingPong();
        this.processMessageQueue();
        this.emit('connected', { 
          timestamp: new Date().toISOString(),
          url: url
        });
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.handleMessage(data);
        } catch (error) {
          console.error('❌ Failed to parse WebSocket message:', error);
          this.emit('error', { 
            type: 'parse_error', 
            error: error.message,
            rawData: event.data
          });
        }
      };

      this.ws.onclose = (event) => {
        console.log(`🔌 WebSocket disconnected: ${event.code} - ${event.reason}`);
        this.connectionState = 'CLOSED';
        this.stopPingPong();
        
        this.emit('disconnected', { 
          code: event.code, 
          reason: event.reason,
          wasClean: event.wasClean,
          timestamp: new Date().toISOString()
        });
        
        // Auto-reconnect if connection was not closed cleanly
        if (!event.wasClean && 
            this.reconnectAttempts < this.maxReconnectAttempts && 
            !this.isReconnecting) {
          this.scheduleReconnect(url);
        }
      };

      this.ws.onerror = (error) => {
        console.error('❌ WebSocket error:', error);
        this.connectionState = 'ERROR';
        this.emit('error', { 
          type: 'connection_error', 
          error: error.message || 'WebSocket connection failed',
          timestamp: new Date().toISOString()
        });
      };

    } catch (error) {
      console.error('❌ Failed to create WebSocket connection:', error);
      this.connectionState = 'ERROR';
      this.emit('error', { 
        type: 'initialization_error', 
        error: error.message 
      });
    }
  }

  /**
   * Disconnect from WebSocket server
   */
  disconnect() {
    if (this.ws) {
      this.connectionState = 'CLOSING';
      this.stopPingPong();
      this.ws.close(1000, 'Client disconnecting');
      this.ws = null;
      this.isReconnecting = false;
      this.messageQueue = [];
    }
  }

  /**
   * Send data to WebSocket server
   * @param {Object} data - Data to send
   * @returns {boolean} - Success status
   */
  send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      try {
        const message = JSON.stringify({
          ...data,
          timestamp: Date.now(),
          id: this.generateMessageId()
        });
        this.ws.send(message);
        return true;
      } catch (error) {
        console.error('❌ Failed to send WebSocket message:', error);
        this.emit('error', { 
          type: 'send_error', 
          error: error.message,
          data: data
        });
        return false;
      }
    } else {
      // Queue message for later if disconnected
      this.messageQueue.push(data);
      console.warn('⚠️ WebSocket not connected. Message queued.', this.connectionState);
      return false;
    }
  }

  /**
   * Send audio data
   * @param {ArrayBuffer|Uint8Array} audioData - Audio data to send
   * @returns {boolean} - Success status
   */
  sendAudio(audioData) {
    const audioArray = audioData instanceof ArrayBuffer 
      ? Array.from(new Uint8Array(audioData))
      : Array.from(audioData);

    return this.send({
      type: 'audio_data',
      data: audioArray,
      format: 'webm',
      sampleRate: 16000
    });
  }

  /**
   * Send text input
   * @param {string} text - Text to send
   * @param {string} sessionId - Session ID
   * @returns {boolean} - Success status
   */
  sendText(text, sessionId = null) {
    return this.send({
      type: 'text_input',
      text: text,
      session_id: sessionId || this.generateSessionId()
    });
  }

  /**
   * Start voice session
   * @param {Object} options - Session options
   * @returns {boolean} - Success status
   */
  startVoiceSession(options = {}) {
    const sessionId = this.generateSessionId();
    return this.send({
      type: 'start_session',
      session_id: sessionId,
      options: {
        language: 'en-US',
        model: 'nova-2',
        ...options
      }
    });
  }

  /**
   * End voice session
   * @returns {boolean} - Success status
   */
  endVoiceSession() {
    return this.send({
      type: 'end_session'
    });
  }

  /**
   * Schedule reconnection attempt
   * @param {string} url - WebSocket URL
   */
  scheduleReconnect(url) {
    if (this.isReconnecting) return;
    
    this.isReconnecting = true;
    this.reconnectAttempts++;
    
    const delay = Math.min(
      this.reconnectInterval * Math.pow(2, this.reconnectAttempts - 1),
      30000 // Max 30 seconds
    );
    
    console.log(`🔄 Scheduling WebSocket reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts}) in ${delay}ms`);
    
    this.emit('reconnecting', {
      attempt: this.reconnectAttempts,
      maxAttempts: this.maxReconnectAttempts,
      delay: delay
    });
    
    setTimeout(() => {
      if (this.connectionState === 'CLOSED' && this.isReconnecting) {
        this.connect(url);
      }
    }, delay);
  }

  /**
   * Process queued messages after reconnection
   */
  processMessageQueue() {
    if (this.messageQueue.length > 0) {
      console.log(`📤 Processing ${this.messageQueue.length} queued messages`);
      const queue = [...this.messageQueue];
      this.messageQueue = [];
      
      queue.forEach(message => {
        this.send(message);
      });
    }
  }

  /**
   * Start ping-pong for connection health check
   */
  startPingPong() {
    this.stopPingPong(); // Clear any existing intervals
    
    this.pingInterval = setInterval(() => {
      if (this.isConnected()) {
        this.send({ type: 'ping' });
        
        // Set pong timeout
        this.pongTimeout = setTimeout(() => {
          console.warn('⚠️ Ping timeout - connection may be lost');
          if (this.ws) {
            this.ws.close(1006, 'Ping timeout');
          }
        }, 10000); // 10 second timeout
      }
    }, 30000); // Ping every 30 seconds
  }

  /**
   * Stop ping-pong
   */
  stopPingPong() {
    if (this.pingInterval) {
      clearInterval(this.pingInterval);
      this.pingInterval = null;
    }
    if (this.pongTimeout) {
      clearTimeout(this.pongTimeout);
      this.pongTimeout = null;
    }
  }

  /**
   * Handle incoming messages
   * @param {Object} data - Received data
   */
  handleMessage(data) {
    // Handle pong response
    if (data.type === 'pong') {
      if (this.pongTimeout) {
        clearTimeout(this.pongTimeout);
        this.pongTimeout = null;
      }
      this.emit('pong', data);
      return;
    }

    // Emit general message event
    this.emit('message', data);
    
    // Emit specific event types
    if (data.type) {
      this.emit(data.type, data);
    }

    // Log message for debugging
    if (process.env.NODE_ENV === 'development') {
      console.log('📨 WebSocket message:', data.type, data);
    }
  }

  /**
   * Register event listener
   * @param {string} event - Event name
   * @param {Function} callback - Callback function
   */
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event).push(callback);
  }

  /**
   * Remove event listener
   * @param {string} event - Event name
   * @param {Function} callback - Callback function to remove
   */
  off(event, callback) {
    const callbacks = this.listeners.get(event);
    if (callbacks) {
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    }
  }

  /**
   * Remove all listeners for an event
   * @param {string} event - Event name
   */
  removeAllListeners(event) {
    if (event) {
      this.listeners.delete(event);
    } else {
      this.listeners.clear();
    }
  }

  /**
   * Emit event to all listeners
   * @param {string} event - Event name
   * @param {*} data - Event data
   */
  emit(event, data) {
    const callbacks = this.listeners.get(event);
    if (callbacks) {
      callbacks.forEach(callback => {
        try {
          callback(data);
        } catch (error) {
          console.error(`❌ Error in event listener for ${event}:`, error);
        }
      });
    }
  }

  /**
   * Check if WebSocket is connected
   * @returns {boolean} - Connection status
   */
  isConnected() {
    return this.ws && this.ws.readyState === WebSocket.OPEN;
  }

  /**
   * Get connection state
   * @returns {string} - Connection state
   */
  getConnectionState() {
    return this.connectionState;
  }

  /**
   * Get connection statistics
   * @returns {Object} - Connection stats
   */
  getStats() {
    return {
      connectionState: this.connectionState,
      reconnectAttempts: this.reconnectAttempts,
      maxReconnectAttempts: this.maxReconnectAttempts,
      isConnected: this.isConnected(),
      isReconnecting: this.isReconnecting,
      queuedMessages: this.messageQueue.length,
      listeners: Object.fromEntries(
        Array.from(this.listeners.entries()).map(([event, callbacks]) => [
          event,
          callbacks.length
        ])
      ),
      readyState: this.ws ? this.ws.readyState : -1
    };
  }

  /**
   * Generate unique message ID
   * @returns {string} - Message ID
   */
  generateMessageId() {
    return `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * Generate unique session ID
   * @returns {string} - Session ID
   */
  generateSessionId() {
    return `sess_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * Reset connection state and clear all data
   */
  reset() {
    this.disconnect();
    this.reconnectAttempts = 0;
    this.connectionState = 'CLOSED';
    this.isReconnecting = false;
    this.messageQueue = [];
    this.removeAllListeners();
  }

  /**
   * Test connection with ping
   * @returns {Promise<boolean>} - Test result
   */
  async testConnection() {
    return new Promise((resolve) => {
      if (!this.isConnected()) {
        resolve(false);
        return;
      }

      const timeout = setTimeout(() => {
        this.off('pong', handlePong);
        resolve(false);
      }, 5000);

      const handlePong = () => {
        clearTimeout(timeout);
        this.off('pong', handlePong);
        resolve(true);
      };

      this.on('pong', handlePong);
      this.send({ type: 'ping' });
    });
  }

  /**
   * Get available voice services from server
   * @returns {Promise<Object>} - Available services
   */
  async getAvailableServices() {
    return new Promise((resolve, reject) => {
      if (!this.isConnected()) {
        reject(new Error('WebSocket not connected'));
        return;
      }

      const timeout = setTimeout(() => {
        this.off('services_info', handleServicesInfo);
        reject(new Error('Timeout waiting for services info'));
      }, 10000);

      const handleServicesInfo = (data) => {
        clearTimeout(timeout);
        this.off('services_info', handleServicesInfo);
        resolve(data.services || {});
      };

      this.on('services_info', handleServicesInfo);
      this.send({ type: 'get_services_info' });
    });
  }

  /**
   * Send keep-alive message
   */
  sendKeepAlive() {
    this.send({ type: 'keep_alive' });
  }

  /**
   * Get WebSocket ready state as string
   * @returns {string} - Ready state
   */
  getReadyStateString() {
    if (!this.ws) return 'NO_SOCKET';
    
    const states = {
      0: 'CONNECTING',
      1: 'OPEN', 
      2: 'CLOSING',
      3: 'CLOSED'
    };
    
    return states[this.ws.readyState] || 'UNKNOWN';
  }
}

// Create and export singleton instance
export const wsService = new WebSocketService();

// Export class for creating multiple instances if needed
export { WebSocketService };

// Default export
export default wsService;