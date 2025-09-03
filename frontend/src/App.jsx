// App.jsx
import React, { useState } from 'react';
import Header from './components/common/Header';
import Sidebar from './components/common/Sidebar';
import Dashboard from './components/dashboard/Dashboard';
import VoiceChat from './components/voice/VoiceChat';
import AppointmentList from './components/appointments/AppointmentList';
import PatientList from './components/patients/PatientList';
import DoctorList from './components/doctors/DoctorList';
import { AppProvider } from './context/AppContext';
import './App.css';

const App = () => {
  const [currentView, setCurrentView] = useState('dashboard');
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const renderCurrentView = () => {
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

  return (
    <AppProvider>
      <div className="min-h-screen bg-gray-50">
        <Header 
          onMenuClick={() => setSidebarOpen(!sidebarOpen)}
          sidebarOpen={sidebarOpen}
        />
        
        <div className="flex">
          <Sidebar 
            currentView={currentView}
            onViewChange={setCurrentView}
            isOpen={sidebarOpen}
            onClose={() => setSidebarOpen(false)}
          />
          
          <main className="flex-1 lg:ml-64 pt-16">
            <div className="p-4 lg:p-6">
              {renderCurrentView()}
            </div>
          </main>
        </div>
      </div>
    </AppProvider>
  );
};

export default App;