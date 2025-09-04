// components/common/Sidebar.jsx - Fully responsive version
import React from 'react';
import { 
  LayoutDashboard, 
  Mic, 
  Calendar, 
  Users, 
  UserCheck, 
  X,
  Home,
  Settings,
  HelpCircle
} from 'lucide-react';

const Sidebar = ({ currentView, onViewChange, isOpen, onClose }) => {
  const menuItems = [
    { 
      id: 'dashboard', 
      label: 'Dashboard', 
      icon: LayoutDashboard, 
      description: 'Overview & stats' 
    },
    { 
      id: 'voice-chat', 
      label: 'Voice Chat', 
      icon: Mic, 
      description: 'AI Voice Assistant',
      highlight: true 
    },
    { 
      id: 'appointments', 
      label: 'Appointments', 
      icon: Calendar, 
      description: 'Manage bookings' 
    },
    { 
      id: 'patients', 
      label: 'Patients', 
      icon: Users, 
      description: 'Patient records' 
    },
    { 
      id: 'doctors', 
      label: 'Doctors', 
      icon: UserCheck, 
      description: 'Staff management' 
    },
  ];

  const bottomMenuItems = [
    { 
      id: 'settings', 
      label: 'Settings', 
      icon: Settings, 
      description: 'App configuration' 
    },
    { 
      id: 'help', 
      label: 'Help', 
      icon: HelpCircle, 
      description: 'Support & docs' 
    },
  ];

  const handleItemClick = (viewId) => {
    onViewChange(viewId);
    // Auto-close on mobile after selection
    if (window.innerWidth < 1024) {
      setTimeout(() => onClose(), 150);
    }
  };

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  return (
    <>
      {/* Mobile Backdrop Overlay */}
      {isOpen && (
        <div 
          className="fixed inset-0 z-40 bg-black bg-opacity-50 transition-opacity duration-300 lg:hidden"
          onClick={handleBackdropClick}
          aria-hidden="true"
        />
      )}
      
      {/* Sidebar */}
      <aside 
        id="sidebar"
        className={`
          fixed top-0 left-0 z-50 h-full w-80 bg-white shadow-xl transform transition-transform duration-300 ease-in-out
          border-r border-gray-200
          ${isOpen ? 'translate-x-0' : '-translate-x-full'}
          lg:translate-x-0 lg:static lg:z-auto lg:w-64 lg:shadow-none
        `}
        role="navigation"
        aria-label="Main navigation"
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 lg:p-6 border-b border-gray-200 bg-gradient-to-r from-blue-50 to-indigo-50 lg:bg-none">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg">
              <Mic className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">DocTalk AI</h1>
              <p className="text-xs text-gray-500 hidden sm:block lg:block">Medical Assistant</p>
            </div>
          </div>
          
          {/* Close button - only visible on mobile */}
          <button
            onClick={onClose}
            className="p-2 rounded-lg text-gray-500 hover:text-gray-700 hover:bg-gray-100 transition-colors lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-6 w-6" />
          </button>
        </div>

        {/* Navigation Content */}
        <div className="flex flex-col h-full">
          {/* Main Navigation */}
          <nav className="flex-1 px-4 py-6 space-y-2 overflow-y-auto">
            <div className="space-y-1">
              {menuItems.map((item) => {
                const Icon = item.icon;
                const isActive = currentView === item.id;
                
                return (
                  <button
                    key={item.id}
                    onClick={() => handleItemClick(item.id)}
                    className={`
                      w-full group flex items-center px-3 py-3 text-sm font-medium rounded-xl transition-all duration-200
                      ${isActive
                        ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-lg transform scale-[1.02]'
                        : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                      }
                      ${item.highlight && !isActive ? 'ring-2 ring-blue-200 hover:ring-blue-300' : ''}
                    `}
                    aria-current={isActive ? 'page' : undefined}
                  >
                    <Icon className={`
                      h-5 w-5 mr-3 flex-shrink-0 transition-colors
                      ${isActive ? 'text-white' : 'text-gray-500 group-hover:text-gray-700'}
                    `} />
                    
                    <div className="flex-1 text-left">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold">{item.label}</span>
                        {item.highlight && !isActive && (
                          <span className="ml-2 w-2 h-2 bg-blue-500 rounded-full animate-pulse" />
                        )}
                      </div>
                      <p className={`
                        text-xs mt-0.5 
                        ${isActive ? 'text-blue-100' : 'text-gray-500'}
                      `}>
                        {item.description}
                      </p>
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Quick Stats */}
            <div className="mt-8 p-4 bg-gradient-to-br from-green-50 to-emerald-50 rounded-xl border border-green-100">
              <h3 className="text-sm font-semibold text-green-900 mb-2">Today's Activity</h3>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-green-700">Appointments</span>
                  <span className="font-semibold text-green-900">12</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-green-700">Voice Sessions</span>
                  <span className="font-semibold text-green-900">8</span>
                </div>
                <div className="w-full bg-green-200 rounded-full h-1.5 mt-2">
                  <div className="bg-green-500 h-1.5 rounded-full" style={{width: '75%'}}></div>
                </div>
                <p className="text-xs text-green-600 text-center">75% capacity</p>
              </div>
            </div>
          </nav>

          {/* Bottom Navigation */}
          <div className="px-4 py-4 border-t border-gray-200 space-y-1">
            {bottomMenuItems.map((item) => {
              const Icon = item.icon;
              const isActive = currentView === item.id;
              
              return (
                <button
                  key={item.id}
                  onClick={() => handleItemClick(item.id)}
                  className={`
                    w-full group flex items-center px-3 py-2 text-sm font-medium rounded-lg transition-all duration-200
                    ${isActive
                      ? 'bg-gray-100 text-gray-900'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                    }
                  `}
                >
                  <Icon className="h-4 w-4 mr-3 text-gray-500 group-hover:text-gray-700" />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </div>

          {/* System Status */}
          <div className="px-4 py-3 border-t border-gray-100 bg-gray-50">
            <div className="text-center">
              <div className="flex items-center justify-center space-x-2 mb-2">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-xs text-gray-600 font-medium">System Online</span>
              </div>
              <p className="text-xs text-gray-500">DocTalk AI v1.0.0</p>
              <p className="text-xs text-gray-400">Real-time Voice Assistant</p>
            </div>
          </div>
        </div>
      </aside>

      {/* Push content on desktop when sidebar is open */}
      <div className={`
        hidden lg:block transition-all duration-300 ease-in-out
        ${isOpen ? 'lg:ml-64' : 'lg:ml-0'}
      `} />
    </>
  );
};

export default Sidebar;