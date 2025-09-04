// App.jsx - Responsive and improved layout
import React, { useState, useEffect } from 'react';
import Header from './components/common/Header';
import Sidebar from './components/common/Sidebar';
import Dashboard from './components/dashboard/Dashboard';
import VoiceChat from './components/voice/VoiceChat';
import AppointmentList from './components/appointments/AppointmentList';
import PatientList from './components/patients/PatientList';
import DoctorList from './components/doctors/DoctorList';
import LoadingSpinner from './components/common/LoadingSpinner';
import ErrorMessage from './components/common/ErrorMessage';
import { AppProvider } from './context/AppContext';
import { apiService } from './services/api';
import './App.css';

const App = () => {
  const [currentView, setCurrentView] = useState('dashboard');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [connectionError, setConnectionError] = useState(null);
  const [appReady, setAppReady] = useState(false);

  // Initialize app and test connection
  useEffect(() => {
    const initializeApp = async () => {
      try {
        setIsLoading(true);
        setConnectionError(null);
        
        console.log('🚀 Initializing DocTalk AI...');
        
        // Test backend connection
        const connectionTest = await apiService.testConnection();
        
        if (!connectionTest.success) {
          throw new Error(`Backend connection failed: ${connectionTest.error}`);
        }
        
        console.log('✅ Backend connection successful:', connectionTest.message);
        setAppReady(true);
        
      } catch (error) {
        console.error('❌ App initialization failed:', error);
        setConnectionError(error.message);
      } finally {
        setIsLoading(false);
      }
    };

    initializeApp();
  }, []);

  // Handle view changes and close sidebar on mobile
  const handleViewChange = (view) => {
    setCurrentView(view);
    if (window.innerWidth < 1024) {
      setSidebarOpen(false);
    }
  };

  // Handle sidebar toggle
  const handleSidebarToggle = () => {
    setSidebarOpen(!sidebarOpen);
  };

  // Close sidebar when clicking outside on mobile
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (sidebarOpen && window.innerWidth < 1024) {
        const sidebar = document.getElementById('sidebar');
        if (sidebar && !sidebar.contains(event.target)) {
          setSidebarOpen(false);
        }
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [sidebarOpen]);

  // Handle window resize
  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth >= 1024) {
        setSidebarOpen(false); // Reset to let CSS handle desktop layout
      }
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const renderCurrentView = () => {
    if (!appReady) {
      return (
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="text-center">
            <div className="text-6xl mb-4">🏥</div>
            <h2 className="text-xl font-semibold text-gray-900 mb-2">
              Connecting to DocTalk AI
            </h2>
            <p className="text-gray-600">Please wait while we establish connection...</p>
          </div>
        </div>
      );
    }

    switch (currentView) {
      case 'dashboard':
        return <Dashboard />;
      case 'voice-chat':
        return <VoiceChat />;
      case 'appointments':
        return <AppointmentList />;
      case 'patients':
        return <PatientList />;
      case 'doctors':
        return <DoctorList />;
      default:
        return <Dashboard />;
    }
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center">
        <div className="bg-white rounded-2xl shadow-xl p-8 max-w-md w-full mx-4">
          <div className="text-center">
            <div className="text-6xl mb-6">🎙️</div>
            <h1 className="text-2xl font-bold text-gray-900 mb-2">DocTalk AI</h1>
            <p className="text-gray-600 mb-6">Initializing your medical assistant...</p>
            <LoadingSpinner size="large" />
          </div>
        </div>
      </div>
    );
  }

  // Connection error state
  if (connectionError && !appReady) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-red-50 to-pink-100 flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl shadow-xl p-8 max-w-md w-full">
          <div className="text-center">
            <div className="text-6xl mb-6">⚠️</div>
            <h1 className="text-2xl font-bold text-gray-900 mb-2">Connection Error</h1>
            <p className="text-gray-600 mb-6">
              Unable to connect to the DocTalk AI backend server.
            </p>
            <ErrorMessage 
              message={connectionError} 
              variant="error"
            />
            <div className="mt-6 space-y-3">
              <button
                onClick={() => window.location.reload()}
                className="w-full bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
              >
                Retry Connection
              </button>
              <div className="text-sm text-gray-500">
                Make sure the backend server is running on port 8000
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <AppProvider>
      <div className="min-h-screen bg-gray-50 overflow-x-hidden">
        {/* Header */}
        <Header 
          onMenuClick={handleSidebarToggle}
          sidebarOpen={sidebarOpen}
        />
        
        <div className="flex">
          {/* Sidebar */}
          <Sidebar 
            id="sidebar"
            currentView={currentView}
            onViewChange={handleViewChange}
            isOpen={sidebarOpen}
            onClose={() => setSidebarOpen(false)}
          />
          
          {/* Main Content */}
          <main className="flex-1 lg:ml-64 transition-all duration-300 ease-in-out">
            {/* Content Container */}
            <div className="min-h-screen pt-16">
              {/* Connection Error Banner */}
              {connectionError && appReady && (
                <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4 mx-4 mt-4 rounded-r-lg">
                  <div className="flex items-center">
                    <div className="flex-shrink-0">
                      <svg className="h-5 w-5 text-yellow-400" viewBox="0 0 20 20" fill="currentColor">
                        <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                      </svg>
                    </div>
                    <div className="ml-3">
                      <p className="text-sm text-yellow-700">
                        <strong>Warning:</strong> Some features may not work properly due to connection issues.
                      </p>
                    </div>
                    <div className="ml-auto">
                      <button
                        onClick={() => setConnectionError(null)}
                        className="text-yellow-400 hover:text-yellow-600"
                      >
                        <span className="sr-only">Dismiss</span>
                        <svg className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                          <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                        </svg>
                      </button>
                    </div>
                  </div>
                </div>
              )}
              
              {/* Page Content */}
              <div className="p-4 sm:p-6 lg:p-8">
                {renderCurrentView()}
              </div>
            </div>
          </main>
        </div>

        {/* Mobile sidebar overlay */}
        {sidebarOpen && (
          <div 
            className="fixed inset-0 bg-black bg-opacity-50 z-40 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        {/* Offline indicator */}
        <OfflineIndicator />
      </div>
    </AppProvider>
  );
};

// Offline indicator component
const OfflineIndicator = () => {
  const [isOnline, setIsOnline] = useState(navigator.onLine);

  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  if (isOnline) return null;

  return (
    <div className="fixed bottom-4 left-4 right-4 bg-red-600 text-white px-4 py-3 rounded-lg shadow-lg z-50 mx-auto max-w-sm">
      <div className="flex items-center justify-center">
        <svg className="h-5 w-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z" />
        </svg>
        <span className="text-sm font-medium">You are offline</span>
      </div>
    </div>
  );
};

export default App;