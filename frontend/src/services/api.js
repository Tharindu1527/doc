// services/api.js - Updated with proper error handling and connection
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

class APIService {
  constructor() {
    this.baseURL = API_BASE_URL;
    this.token = localStorage.getItem('authToken');
    this.retryAttempts = 3;
    this.retryDelay = 1000;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    // Add auth token if available
    if (this.token) {
      config.headers.Authorization = `Bearer ${this.token}`;
    }

    let lastError;
    
    // Retry mechanism
    for (let attempt = 1; attempt <= this.retryAttempts; attempt++) {
      try {
        console.log(`API Request (attempt ${attempt}):`, url, config.method || 'GET');
        
        const response = await fetch(url, config);
        
        // Handle different response types
        if (!response.ok) {
          const errorText = await response.text();
          let errorData;
          
          try {
            errorData = JSON.parse(errorText);
          } catch {
            errorData = { message: errorText };
          }
          
          throw new Error(
            errorData.detail || 
            errorData.message || 
            `HTTP ${response.status}: ${response.statusText}`
          );
        }

        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
          const data = await response.json();
          console.log(`API Response:`, data);
          return data;
        }
        
        return await response.text();
        
      } catch (error) {
        console.error(`API request failed (attempt ${attempt}):`, error.message);
        lastError = error;
        
        // Don't retry on client errors (4xx)
        if (error.message.includes('HTTP 4')) {
          throw error;
        }
        
        // Wait before retrying (exponential backoff)
        if (attempt < this.retryAttempts) {
          await new Promise(resolve => 
            setTimeout(resolve, this.retryDelay * attempt)
          );
        }
      }
    }
    
    throw lastError;
  }

  // Health check
  async healthCheck() {
    return this.request('/');
  }

  async detailedHealthCheck() {
    return this.request('/api/health');
  }

  // Appointment endpoints
  async getAppointments(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    const endpoint = `/api/appointments${queryString ? `?${queryString}` : ''}`;
    return this.request(endpoint);
  }

  async getAppointment(id) {
    return this.request(`/api/appointments/${id}`);
  }

  async createAppointment(appointmentData) {
    return this.request('/api/appointments', {
      method: 'POST',
      body: JSON.stringify(appointmentData),
    });
  }

  async updateAppointment(id, updateData) {
    return this.request(`/api/appointments/${id}`, {
      method: 'PUT',
      body: JSON.stringify(updateData),
    });
  }

  async deleteAppointment(id) {
    return this.request(`/api/appointments/${id}`, {
      method: 'DELETE',
    });
  }

  async confirmAppointment(id) {
    return this.request(`/api/appointments/${id}/confirm`, {
      method: 'POST',
    });
  }

  async cancelAppointment(id, reason = '') {
    const params = reason ? `?reason=${encodeURIComponent(reason)}` : '';
    return this.request(`/api/appointments/${id}/cancel${params}`, {
      method: 'POST',
    });
  }

  async checkAvailability(doctor, date) {
    return this.request(`/api/appointments/availability/${encodeURIComponent(doctor)}?date=${date}`);
  }

  async getDoctorAppointments(doctor, date = null) {
    const params = date ? `?date=${date}` : '';
    const endpoint = `/api/appointments/doctor/${encodeURIComponent(doctor)}${params}`;
    return this.request(endpoint);
  }

  async searchAppointments(query, limit = 50) {
    return this.request(`/api/appointments/search?q=${encodeURIComponent(query)}&limit=${limit}`);
  }

  async getAppointmentStats() {
    return this.request('/api/appointments/stats');
  }

  // Patient endpoints
  async getPatients(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    const endpoint = `/api/patients${queryString ? `?${queryString}` : ''}`;
    return this.request(endpoint);
  }

  async getPatient(id) {
    return this.request(`/api/patients/${id}`);
  }

  async createPatient(patientData) {
    return this.request('/api/patients', {
      method: 'POST',
      body: JSON.stringify(patientData),
    });
  }

  async updatePatient(id, updateData) {
    return this.request(`/api/patients/${id}`, {
      method: 'PUT',
      body: JSON.stringify(updateData),
    });
  }

  async deletePatient(id) {
    return this.request(`/api/patients/${id}`, {
      method: 'DELETE',
    });
  }

  async getPatientByEmail(email) {
    return this.request(`/api/patients/by-email/${encodeURIComponent(email)}`);
  }

  async searchPatients(query, limit = 50) {
    return this.request(`/api/patients/search?q=${encodeURIComponent(query)}&limit=${limit}`);
  }

  async getPatientStats() {
    return this.request('/api/patients/stats');
  }

  // Doctor endpoints
  async getDoctors(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    const endpoint = `/api/doctors${queryString ? `?${queryString}` : ''}`;
    return this.request(endpoint);
  }

  async getDoctor(id) {
    return this.request(`/api/doctors/${id}`);
  }

  async createDoctor(doctorData) {
    return this.request('/api/doctors', {
      method: 'POST',
      body: JSON.stringify(doctorData),
    });
  }

  async updateDoctor(id, updateData) {
    return this.request(`/api/doctors/${id}`, {
      method: 'PUT',
      body: JSON.stringify(updateData),
    });
  }

  async deleteDoctor(id) {
    return this.request(`/api/doctors/${id}`, {
      method: 'DELETE',
    });
  }

  async getDoctorAvailability(doctorId, date) {
    return this.request(`/api/doctors/${doctorId}/availability?date=${date}`);
  }

  async getDoctorAppointmentsByDoctorId(doctorId, date = null) {
    const params = date ? `?date=${date}` : '';
    return this.request(`/api/doctors/${doctorId}/appointments${params}`);
  }

  async toggleDoctorAvailability(doctorId) {
    return this.request(`/api/doctors/${doctorId}/toggle-availability`, {
      method: 'POST',
    });
  }

  async updateDoctorWorkingHours(doctorId, workingHours) {
    return this.request(`/api/doctors/${doctorId}/working-hours`, {
      method: 'POST',
      body: JSON.stringify(workingHours),
    });
  }

  async searchDoctors(query, limit = 50) {
    return this.request(`/api/doctors/search?q=${encodeURIComponent(query)}&limit=${limit}`);
  }

  async getDoctorStats() {
    return this.request('/api/doctors/stats');
  }

  async getDoctorPersonalStats(doctorId) {
    return this.request(`/api/doctors/${doctorId}/stats`);
  }

  async getAvailableDoctorsNow() {
    return this.request('/api/doctors/available-now');
  }

  async getSpecialties() {
    return this.request('/api/doctors/specialties');
  }

  // Voice endpoints
  async transcribeAudio(audioFile) {
    const formData = new FormData();
    formData.append('audio_file', audioFile);
    
    return this.request('/api/voice/transcribe', {
      method: 'POST',
      body: formData,
      headers: {} // Let browser set Content-Type for FormData
    });
  }

  async processVoiceCommand(requestData) {
    return this.request('/api/voice/process', {
      method: 'POST',
      body: JSON.stringify(requestData),
    });
  }

  async synthesizeSpeech(requestData) {
    return this.request('/api/voice/synthesize', {
      method: 'POST',
      body: JSON.stringify(requestData),
    });
  }

  async processCompleteVoicePipeline(audioFile, context = null, sessionId = null) {
    const formData = new FormData();
    formData.append('audio_file', audioFile);
    
    if (context) {
      formData.append('context', context);
    }
    
    if (sessionId) {
      formData.append('session_id', sessionId);
    }
    
    return this.request('/api/voice/complete-pipeline', {
      method: 'POST',
      body: formData,
      headers: {} // Let browser set Content-Type for FormData
    });
  }

  async getConversationHistory(sessionId, limit = 50) {
    return this.request(`/api/voice/conversation-history/${sessionId}?limit=${limit}`);
  }

  async clearConversationHistory(sessionId) {
    return this.request(`/api/voice/conversation-history/${sessionId}`, {
      method: 'DELETE',
    });
  }

  async getVoiceAnalytics(days = 30) {
    return this.request(`/api/voice/analytics?days=${days}`);
  }

  async testVoiceServices() {
    return this.request('/api/voice/test-connection', {
      method: 'POST',
    });
  }

  // Utility methods
  setAuthToken(token) {
    this.token = token;
    if (token) {
      localStorage.setItem('authToken', token);
    } else {
      localStorage.removeItem('authToken');
    }
  }

  getAuthToken() {
    return this.token;
  }

  clearAuthToken() {
    this.token = null;
    localStorage.removeItem('authToken');
  }

  // Connection testing
  async testConnection() {
    try {
      const response = await this.healthCheck();
      return {
        success: true,
        status: response.status,
        message: response.message,
        services: response.services
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        message: 'Failed to connect to server'
      };
    }
  }

  // Batch operations
  async batchCreateAppointments(appointments) {
    return this.request('/api/appointments/batch', {
      method: 'POST',
      body: JSON.stringify({ appointments }),
    });
  }

  async batchUpdateAppointments(updates) {
    return this.request('/api/appointments/batch', {
      method: 'PUT',
      body: JSON.stringify({ updates }),
    });
  }

  // Export/Import operations
  async exportAppointments(filters = {}) {
    const queryString = new URLSearchParams(filters).toString();
    const endpoint = `/api/appointments/export${queryString ? `?${queryString}` : ''}`;
    return this.request(endpoint);
  }

  async importAppointments(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    return this.request('/api/appointments/import', {
      method: 'POST',
      body: formData,
      headers: {}
    });
  }

  // Dashboard data
  async getDashboardData() {
    try {
      const [appointments, patients, doctors, stats] = await Promise.all([
        this.getAppointments({ limit: 10 }),
        this.getPatients({ limit: 5 }),
        this.getDoctors({ limit: 5 }),
        this.getAppointmentStats()
      ]);

      return {
        success: true,
        data: {
          appointments,
          patients,
          doctors,
          stats
        }
      };
    } catch (error) {
      return {
        success: false,
        error: error.message
      };
    }
  }

  // Real-time notifications (if supported)
  async subscribeToNotifications(callback) {
    // This would typically use Server-Sent Events or WebSockets
    const eventSource = new EventSource(`${this.baseURL}/api/notifications/stream`);
    
    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        callback(data);
      } catch (error) {
        console.error('Failed to parse notification:', error);
      }
    };

    eventSource.onerror = (error) => {
      console.error('Notification stream error:', error);
    };

    return eventSource;
  }
}

// Create and export singleton instance
export const apiService = new APIService();

// WebSocket Service for real-time communication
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

  connect(url = null) {
    try {
      // Determine WebSocket URL
      if (!url) {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = process.env.REACT_APP_WS_HOST || window.location.host.replace(':3000', ':8000');
        url = `${protocol}//${host}/ws/voice`;
      }

      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        console.log('⚠️ WebSocket already connected');
        return;
      }

      console.log('🔌 Connecting to WebSocket:', url);
      this.connectionState = 'CONNECTING';
      this.ws = new WebSocket(url);
      
      this.ws.onopen = () => {
        console.log('✅ WebSocket connected');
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
  }

  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event).push(callback);
  }

  off(event, callback) {
    const callbacks = this.listeners.get(event);
    if (callbacks) {
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    }
  }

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

  isConnected() {
    return this.ws && this.ws.readyState === WebSocket.OPEN;
  }

  generateMessageId() {
    return `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
}

export const wsService = new WebSocketService();

// Default export
export default apiService;