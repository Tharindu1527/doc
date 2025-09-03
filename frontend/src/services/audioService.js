// services/audioService.js
class AudioService {
  constructor() {
    this.mediaRecorder = null;
    this.audioStream = null;
    this.audioContext = null;
    this.analyser = null;
    this.audioChunks = [];
    this.isRecording = false;
    this.audioWorkletNode = null;
    this.recordingStartTime = null;
  }

  /**
   * Check if audio recording is supported
   * @returns {boolean} - Support status
   */
  isSupported() {
    return !!(
      navigator.mediaDevices &&
      navigator.mediaDevices.getUserMedia &&
      window.MediaRecorder &&
      window.AudioContext
    );
  }

  /**
   * Request microphone permission
   * @returns {Promise<MediaStream>} - Audio stream
   */
  async requestMicrophonePermission() {
    try {
      if (!this.isSupported()) {
        throw new Error('Audio recording is not supported in this browser');
      }

      const constraints = {
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 16000,
          channelCount: 1
        }
      };

      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      console.log('🎤 Microphone permission granted');
      return stream;
    } catch (error) {
      console.error('❌ Microphone permission denied:', error);
      
      let message = 'Microphone access is required for voice features';
      if (error.name === 'NotAllowedError') {
        message = 'Microphone permission was denied. Please enable it in browser settings.';
      } else if (error.name === 'NotFoundError') {
        message = 'No microphone found. Please connect a microphone and try again.';
      } else if (error.name === 'NotReadableError') {
        message = 'Microphone is already in use by another application.';
      }
      
      throw new Error(message);
    }
  }

  /**
   * Start audio recording
   * @param {Function} onDataAvailable - Callback for audio data
   * @param {Object} options - Recording options
   * @returns {Promise<boolean>} - Success status
   */
  async startRecording(onDataAvailable = null, options = {}) {
    try {
      if (this.isRecording) {
        console.warn('⚠️ Recording is already in progress');
        return false;
      }

      // Request microphone access
      this.audioStream = await this.requestMicrophonePermission();
      
      // Setup audio context for analysis
      await this._setupAudioContext();
      
      // Setup MediaRecorder
      await this._setupMediaRecorder(onDataAvailable, options);
      
      // Start recording
      this.mediaRecorder.start(options.timeslice || 100); // 100ms chunks for real-time
      this.isRecording = true;
      this.recordingStartTime = Date.now();
      
      console.log('🎙️ Recording started');
      return true;
      
    } catch (error) {
      console.error('❌ Failed to start recording:', error);
      await this._cleanup();
      throw error;
    }
  }

  /**
   * Stop audio recording
   * @returns {Promise<Blob>} - Recorded audio blob
   */
  async stopRecording() {
    return new Promise((resolve, reject) => {
      if (!this.isRecording || !this.mediaRecorder) {
        resolve(null);
        return;
      }

      this.mediaRecorder.onstop = async () => {
        try {
          const duration = Date.now() - this.recordingStartTime;
          console.log(`🛑 Recording stopped (${duration}ms)`);
          
          let audioBlob = null;
          if (this.audioChunks.length > 0) {
            audioBlob = new Blob(this.audioChunks, { 
              type: 'audio/webm;codecs=opus' 
            });
            console.log(`📦 Audio blob created: ${(audioBlob.size / 1024).toFixed(2)} KB`);
          }
          
          await this._cleanup();
          resolve(audioBlob);
        } catch (error) {
          reject(error);
        }
      };

      this.mediaRecorder.onerror = (event) => {
        console.error('❌ MediaRecorder error:', event.error);
        this._cleanup();
        reject(event.error);
      };

      this.isRecording = false;
      this.mediaRecorder.stop();
    });
  }

  /**
   * Setup audio context for real-time analysis
   * @private
   */
  async _setupAudioContext() {
    try {
      this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
        sampleRate: 16000
      });
      
      // Resume audio context if suspended (browser autoplay policy)
      if (this.audioContext.state === 'suspended') {
        await this.audioContext.resume();
      }
      
      // Create analyser for audio visualization
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 256;
      this.analyser.smoothingTimeConstant = 0.8;
      
      // Connect audio stream to analyser
      const source = this.audioContext.createMediaStreamSource(this.audioStream);
      source.connect(this.analyser);
      
      console.log('🔊 Audio context setup complete');
    } catch (error) {
      console.error('❌ Failed to setup audio context:', error);
      throw error;
    }
  }

  /**
   * Setup MediaRecorder for recording
   * @param {Function} onDataAvailable - Callback for audio data
   * @param {Object} options - Recording options
   * @private
   */
  async _setupMediaRecorder(onDataAvailable, options) {
    try {
      // Determine the best MIME type
      const mimeType = this._getBestMimeType();
      
      this.mediaRecorder = new MediaRecorder(this.audioStream, {
        mimeType: mimeType,
        audioBitsPerSecond: options.bitRate || 128000
      });
      
      this.audioChunks = [];
      
      this.mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          this.audioChunks.push(event.data);
          
          // Call callback with audio data
          if (onDataAvailable) {
            onDataAvailable(event.data);
          }
        }
      };
      
      console.log(`📼 MediaRecorder setup with ${mimeType}`);
    } catch (error) {
      console.error('❌ Failed to setup MediaRecorder:', error);
      throw error;
    }
  }

  /**
   * Get best supported MIME type for recording
   * @returns {string} - MIME type
   * @private
   */
  _getBestMimeType() {
    const types = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/mp4',
      'audio/wav'
    ];
    
    for (const type of types) {
      if (MediaRecorder.isTypeSupported(type)) {
        return type;
      }
    }
    
    return 'audio/webm'; // Fallback
  }

  /**
   * Get current audio level (0-1)
   * @returns {number} - Audio level
   */
  getAudioLevel() {
    if (!this.analyser) return 0;

    const dataArray = new Uint8Array(this.analyser.frequencyBinCount);
    this.analyser.getByteFrequencyData(dataArray);
    
    // Calculate average amplitude
    const average = dataArray.reduce((sum, value) => sum + value, 0) / dataArray.length;
    
    // Normalize to 0-1 range
    return average / 255;
  }

  /**
   * Get audio frequency data for visualization
   * @returns {Uint8Array} - Frequency data
   */
  getFrequencyData() {
    if (!this.analyser) return new Uint8Array(0);
    
    const dataArray = new Uint8Array(this.analyser.frequencyBinCount);
    this.analyser.getByteFrequencyData(dataArray);
    return dataArray;
  }

  /**
   * Get audio time domain data for waveform
   * @returns {Uint8Array} - Time domain data
   */
  getTimeDomainData() {
    if (!this.analyser) return new Uint8Array(0);
    
    const dataArray = new Uint8Array(this.analyser.fftSize);
    this.analyser.getByteTimeDomainData(dataArray);
    return dataArray;
  }

  /**
   * Play audio from data
   * @param {ArrayBuffer|Uint8Array|Blob} audioData - Audio data
   * @param {Object} options - Playback options
   * @returns {Promise<void>} - Playback promise
   */
  async playAudio(audioData, options = {}) {
    try {
      let audioBlob;
      
      if (audioData instanceof Blob) {
        audioBlob = audioData;
      } else if (audioData instanceof ArrayBuffer) {
        audioBlob = new Blob([audioData], { type: 'audio/mpeg' });
      } else if (audioData instanceof Uint8Array) {
        audioBlob = new Blob([audioData.buffer], { type: 'audio/mpeg' });
      } else {
        throw new Error('Unsupported audio data format');
      }
      
      const audioUrl = URL.createObjectURL(audioBlob);
      const audio = new Audio(audioUrl);
      
      // Set volume
      audio.volume = options.volume || 1.0;
      
      return new Promise((resolve, reject) => {
        audio.onended = () => {
          URL.revokeObjectURL(audioUrl);
          resolve();
        };
        
        audio.onerror = (error) => {
          URL.revokeObjectURL(audioUrl);
          reject(new Error(`Audio playback failed: ${error.message}`));
        };
        
        audio.onloadeddata = () => {
          console.log(`🔊 Playing audio: ${(audioBlob.size / 1024).toFixed(2)} KB`);
        };
        
        audio.play().catch(reject);
      });
    } catch (error) {
      console.error('❌ Audio playback error:', error);
      throw error;
    }
  }

  /**
   * Convert audio blob to array buffer
   * @param {Blob} blob - Audio blob
   * @returns {Promise<ArrayBuffer>} - Array buffer
   */
  async blobToArrayBuffer(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(new Error('Failed to read blob'));
      reader.readAsArrayBuffer(blob);
    });
  }

  /**
   * Convert audio blob to base64
   * @param {Blob} blob - Audio blob
   * @returns {Promise<string>} - Base64 string
   */
  async blobToBase64(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result.split(',')[1]);
      reader.onerror = () => reject(new Error('Failed to read blob'));
      reader.readAsDataURL(blob);
    });
  }

  /**
   * Get recording status
   * @returns {boolean} - Recording status
   */
  isRecordingActive() {
    return this.isRecording;
  }

  /**
   * Get recording duration
   * @returns {number} - Duration in milliseconds
   */
  getRecordingDuration() {
    if (!this.recordingStartTime) return 0;
    return Date.now() - this.recordingStartTime;
  }

  /**
   * Get supported audio formats
   * @returns {Array<string>} - Supported formats
   */
  getSupportedFormats() {
    const formats = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/mp4',
      'audio/wav',
      'audio/ogg'
    ];
    
    return formats.filter(format => MediaRecorder.isTypeSupported(format));
  }

  /**
   * Cleanup audio resources
   * @private
   */
  async _cleanup() {
    try {
      // Stop all tracks
      if (this.audioStream) {
        this.audioStream.getTracks().forEach(track => {
          track.stop();
          console.log('🛑 Audio track stopped');
        });
        this.audioStream = null;
      }
      
      // Close audio context
      if (this.audioContext && this.audioContext.state !== 'closed') {
        await this.audioContext.close();
        this.audioContext = null;
        console.log('🔇 Audio context closed');
      }
      
      // Reset recording state
      this.mediaRecorder = null;
      this.analyser = null;
      this.isRecording = false;
      this.recordingStartTime = null;
      
    } catch (error) {
      console.error('❌ Error during cleanup:', error);
    }
  }

  /**
   * Get audio device information
   * @returns {Promise<Array>} - Audio devices
   */
  async getAudioDevices() {
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      return devices
        .filter(device => device.kind === 'audioinput')
        .map(device => ({
          deviceId: device.deviceId,
          label: device.label || `Microphone ${device.deviceId.slice(0, 8)}`,
          groupId: device.groupId
        }));
    } catch (error) {
      console.error('❌ Failed to get audio devices:', error);
      return [];
    }
  }

  /**
   * Test audio input
   * @returns {Promise<boolean>} - Test result
   */
  async testAudioInput() {
    try {
      const stream = await this.requestMicrophonePermission();
      
      // Test for 2 seconds
      const testDuration = 2000;
      const startTime = Date.now();
      
      return new Promise((resolve) => {
        const checkAudio = () => {
          if (Date.now() - startTime >= testDuration) {
            stream.getTracks().forEach(track => track.stop());
            resolve(true);
            return;
          }
          
          setTimeout(checkAudio, 100);
        };
        
        checkAudio();
      });
    } catch (error) {
      console.error('❌ Audio input test failed:', error);
      return false;
    }
  }

  /**
   * Destroy audio service and cleanup all resources
   */
  async destroy() {
    await this._cleanup();
    this.audioChunks = [];
    console.log('🧹 AudioService destroyed');
  }
}

// Create and export singleton instance
export const audioService = new AudioService();

// Export class for creating multiple instances if needed
export { AudioService };

// Default export
export default audioService;