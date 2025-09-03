export const API_ENDPOINTS = {
  APPOINTMENTS: '/appointments',
  PATIENTS: '/patients',
  DOCTORS: '/doctors',
  VOICE: '/voice',
  HEALTH: '/health'
};

export const APPOINTMENT_STATUSES = {
  PENDING: 'pending',
  CONFIRMED: 'confirmed',
  CANCELLED: 'cancelled',
  COMPLETED: 'completed',
  NO_SHOW: 'no_show'
};

export const APPOINTMENT_TYPES = {
  CONSULTATION: 'consultation',
  CHECKUP: 'checkup',
  FOLLOWUP: 'followup',
  EMERGENCY: 'emergency',
  PROCEDURE: 'procedure'
};

export const VOICE_STATES = {
  IDLE: 'idle',
  RECORDING: 'recording',
  PROCESSING: 'processing',
  PLAYING: 'playing'
};

export const WEBSOCKET_EVENTS = {
  CONNECT: 'connected',
  DISCONNECT: 'disconnected',
  MESSAGE: 'message',
  TRANSCRIPT: 'transcript',
  AI_RESPONSE: 'ai_response',
  ERROR: 'error'
};

export const TIME_SLOTS = [
  '09:00', '09:30', '10:00', '10:30', '11:00', '11:30',
  '12:00', '12:30', '13:00', '13:30', '14:00', '14:30',
  '15:00', '15:30', '16:00', '16:30', '17:00'
];

export const DOCTORS = [
  {
    id: 'd1',
    name: 'Dr. Smith',
    specialty: 'General Medicine',
    available: true
  },
  {
    id: 'd2', 
    name: 'Dr. Johnson',
    specialty: 'Cardiology',
    available: true
  }
];