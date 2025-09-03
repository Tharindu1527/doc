// components/doctors/DoctorList.jsx
import React, { useState } from 'react';
import { useApp } from '../../context/AppContext';
import { 
  UserCheck, 
  Search, 
  Plus, 
  Calendar,
  Clock,
  Users,
  Edit,
  Trash2,
  CheckCircle,
  XCircle
} from 'lucide-react';

const DoctorList = () => {
  const { doctors, appointments, dispatch } = useApp();
  const [searchTerm, setSearchTerm] = useState('');

  const filteredDoctors = doctors.filter(doctor =>
    doctor.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    doctor.specialty.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const getDoctorAppointments = (doctorName) => {
    return appointments.filter(apt => apt.doctor === doctorName);
  };

  const getTodayAppointments = (doctorName) => {
    const today = new Date().toISOString().split('T')[0];
    return appointments.filter(apt => 
      apt.doctor === doctorName && apt.date === today
    );
  };

  const toggleAvailability = (doctorId) => {
    const doctor = doctors.find(d => d._id === doctorId);
    if (doctor) {
      // In a real app, this would update via API
      console.log(`Toggle availability for ${doctor.name}`);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Doctors</h2>
          <p className="text-gray-600">Manage doctor profiles and availability</p>
        </div>
        <button className="mt-4 sm:mt-0 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center space-x-2">
          <Plus className="h-4 w-4" />
          <span>Add Doctor</span>
        </button>
      </div>

      {/* Search */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search doctors by name or specialty..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>
      </div>

      {/* Doctors Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredDoctors.length === 0 ? (
          <div className="col-span-full text-center py-12 bg-white rounded-lg shadow">
            <UserCheck className="h-12 w-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No doctors found</h3>
            <p className="text-gray-500 mb-6">
              {searchTerm 
                ? 'Try adjusting your search terms'
                : 'Add your first doctor to get started'
              }
            </p>
            <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center space-x-2 mx-auto">
              <Plus className="h-4 w-4" />
              <span>Add Doctor</span>
            </button>
          </div>
        ) : (
          filteredDoctors.map((doctor) => {
            const doctorAppointments = getDoctorAppointments(doctor.name);
            const todayAppointments = getTodayAppointments(doctor.name);
            
            return (
              <div key={doctor._id} className="bg-white rounded-lg shadow hover:shadow-md transition-shadow">
                <div className="p-6">
                  {/* Doctor Header */}
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center space-x-3">
                      <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center">
                        <UserCheck className="h-6 w-6 text-green-600" />
                      </div>
                      <div>
                        <h3 className="text-lg font-semibold text-gray-900">
                          {doctor.name}
                        </h3>
                        <p className="text-sm text-gray-600">{doctor.specialty}</p>
                      </div>
                    </div>
                    
                    <div className="flex items-center space-x-1">
                      <button className="p-2 text-gray-600 hover:bg-gray-50 rounded-lg">
                        <Edit className="h-4 w-4" />
                      </button>
                      <button className="p-2 text-red-600 hover:bg-red-50 rounded-lg">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>

                  {/* Availability Status */}
                  <div className="flex items-center justify-between mb-4">
                    <span className="text-sm font-medium text-gray-900">
                      Availability
                    </span>
                    <button
                      onClick={() => toggleAvailability(doctor._id)}
                      className={`flex items-center space-x-1 px-2 py-1 rounded-full text-xs font-medium ${
                        doctor.available
                          ? 'bg-green-100 text-green-800'
                          : 'bg-red-100 text-red-800'
                      }`}
                    >
                      {doctor.available ? (
                        <CheckCircle className="h-3 w-3" />
                      ) : (
                        <XCircle className="h-3 w-3" />
                      )}
                      <span>{doctor.available ? 'Available' : 'Unavailable'}</span>
                    </button>
                  </div>

                  {/* Statistics */}
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <div className="text-center p-3 bg-blue-50 rounded-lg">
                      <div className="text-2xl font-bold text-blue-600">
                        {todayAppointments.length}
                      </div>
                      <div className="text-xs text-blue-700">Today</div>
                    </div>
                    <div className="text-center p-3 bg-gray-50 rounded-lg">
                      <div className="text-2xl font-bold text-gray-600">
                        {doctorAppointments.length}
                      </div>
                      <div className="text-xs text-gray-700">Total</div>
                    </div>
                  </div>

                  {/* Quick Info */}
                  <div className="space-y-2 text-sm text-gray-600">
                    <div className="flex items-center space-x-2">
                      <Calendar className="h-3 w-3" />
                      <span>
                        {todayAppointments.length > 0 
                          ? `Next: ${todayAppointments[0]?.time || 'N/A'}`
                          : 'No appointments today'
                        }
                      </span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Users className="h-3 w-3" />
                      <span>
                        {doctorAppointments.length} total patients
                      </span>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="mt-4 pt-4 border-t">
                    <div className="flex space-x-2">
                      <button className="flex-1 bg-blue-50 text-blue-600 px-3 py-2 rounded-lg text-sm font-medium hover:bg-blue-100 flex items-center justify-center space-x-1">
                        <Calendar className="h-3 w-3" />
                        <span>Schedule</span>
                      </button>
                      <button className="flex-1 bg-gray-50 text-gray-600 px-3 py-2 rounded-lg text-sm font-medium hover:bg-gray-100 flex items-center justify-center space-x-1">
                        <Clock className="h-3 w-3" />
                        <span>Hours</span>
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Stats Footer */}
      {filteredDoctors.length > 0 && (
        <div className="bg-white rounded-lg shadow p-4">
          <div className="flex items-center justify-between text-sm text-gray-600">
            <span>
              Showing {filteredDoctors.length} of {doctors.length} doctors
            </span>
            <div className="flex items-center space-x-4">
              <span>
                Available: {doctors.filter(d => d.available).length}
              </span>
              <span>
                Today's appointments: {appointments.filter(apt => 
                  apt.date === new Date().toISOString().split('T')[0]
                ).length}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DoctorList;