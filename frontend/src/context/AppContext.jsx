// context/AppContext.jsx
import React, { createContext, useContext, useReducer, useEffect } from 'react';

const AppContext = createContext();

const initialState = {
  appointments: [],
  patients: [],
  doctors: [],
  isLoading: false,
  error: null,
  voiceState: {
    isRecording: false,
    isProcessing: false,
    transcript: '',
    aiResponse: '',
    isPlaying: false
  },
  stats: {
    totalAppointments: 0,
    todayAppointments: 0,
    totalPatients: 0,
    availableDoctors: 0
  }
};

const appReducer = (state, action) => {
  switch (action.type) {
    case 'SET_LOADING':
      return { ...state, isLoading: action.payload };
    case 'SET_ERROR':
      return { ...state, error: action.payload, isLoading: false };
    case 'SET_APPOINTMENTS':
      return { ...state, appointments: action.payload };
    case 'ADD_APPOINTMENT':
      return { 
        ...state, 
        appointments: [...state.appointments, action.payload],
        stats: { ...state.stats, totalAppointments: state.stats.totalAppointments + 1 }
      };
    case 'UPDATE_APPOINTMENT':
      return {
        ...state,
        appointments: state.appointments.map(apt => 
          apt._id === action.payload._id ? action.payload : apt
        )
      };
    case 'DELETE_APPOINTMENT':
      return {
        ...state,
        appointments: state.appointments.filter(apt => apt._id !== action.payload),
        stats: { ...state.stats, totalAppointments: state.stats.totalAppointments - 1 }
      };
    case 'SET_PATIENTS':
      return { ...state, patients: action.payload };
    case 'SET_DOCTORS':
      return { ...state, doctors: action.payload };
    case 'UPDATE_VOICE_STATE':
      return { 
        ...state, 
        voiceState: { ...state.voiceState, ...action.payload } 
      };
    case 'SET_STATS':
      return { ...state, stats: action.payload };
    default:
      return state;
  }
};

export const AppProvider = ({ children }) => {
  const [state, dispatch] = useReducer(appReducer, initialState);

  // Initialize app data
  useEffect(() => {
    const initializeApp = async () => {
      dispatch({ type: 'SET_LOADING', payload: true });
      try {
        // Initialize sample data
        const sampleAppointments = [
          {
            _id: '1',
            patientId: 'p1',
            patientName: 'John Doe',
            doctor: 'Dr. Smith',
            date: new Date().toISOString().split('T')[0],
            time: '10:00',
            status: 'confirmed',
            type: 'consultation'
          },
          {
            _id: '2',
            patientId: 'p2',
            patientName: 'Jane Smith',
            doctor: 'Dr. Johnson',
            date: new Date(Date.now() + 86400000).toISOString().split('T')[0],
            time: '14:30',
            status: 'pending',
            type: 'checkup'
          }
        ];

        const samplePatients = [
          { _id: 'p1', name: 'John Doe', phone: '+1234567890', email: 'john@email.com' },
          { _id: 'p2', name: 'Jane Smith', phone: '+1234567891', email: 'jane@email.com' }
        ];

        const sampleDoctors = [
          { _id: 'd1', name: 'Dr. Smith', specialty: 'General Medicine', available: true },
          { _id: 'd2', name: 'Dr. Johnson', specialty: 'Cardiology', available: true }
        ];

        dispatch({ type: 'SET_APPOINTMENTS', payload: sampleAppointments });
        dispatch({ type: 'SET_PATIENTS', payload: samplePatients });
        dispatch({ type: 'SET_DOCTORS', payload: sampleDoctors });
        
        // Calculate stats
        const todayAppointments = sampleAppointments.filter(apt => 
          apt.date === new Date().toISOString().split('T')[0]
        ).length;

        dispatch({ 
          type: 'SET_STATS', 
          payload: {
            totalAppointments: sampleAppointments.length,
            todayAppointments,
            totalPatients: samplePatients.length,
            availableDoctors: sampleDoctors.filter(doc => doc.available).length
          }
        });

      } catch (error) {
        dispatch({ type: 'SET_ERROR', payload: error.message });
      } finally {
        dispatch({ type: 'SET_LOADING', payload: false });
      }
    };

    initializeApp();
  }, []);

  const value = {
    ...state,
    dispatch
  };

  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};