// components/patients/PatientCard.jsx
import React from 'react';
import { 
  User, 
  Calendar, 
  Phone, 
  Mail, 
  MapPin,
  Heart,
  AlertTriangle,
  Plus,
  Edit,
  Trash2,
  Clock,
  Users
} from 'lucide-react';

const PatientCard = ({ 
  patient, 
  onEdit, 
  onDelete, 
  onBookAppointment,
  onViewHistory,
  showActions = true,
  appointments = []
}) => {
  const getInitials = (name) => {
    if (!name) return 'PA';
    return name
      .split(' ')
      .map(n => n.charAt(0))
      .join('')
      .toUpperCase()
      .slice(0, 2);
  };

  const getAge = (dateOfBirth) => {
    if (!dateOfBirth) return null;
    const today = new Date();
    const birthDate = new Date(dateOfBirth);
    let age = today.getFullYear() - birthDate.getFullYear();
    const monthDiff = today.getMonth() - birthDate.getMonth();
    
    if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birthDate.getDate())) {
      age--;
    }
    
    return age;
  };

  const formatDate = (dateString) => {
    if (!dateString) return '';
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    });
  };

  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case 'active':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'inactive':
        return 'bg-red-100 text-red-800 border-red-200';
      case 'transferred':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getLastAppointment = () => {
    if (!appointments || appointments.length === 0) return null;
    
    const sortedAppointments = appointments
      .filter(apt => new Date(apt.date) <= new Date())
      .sort((a, b) => new Date(b.date) - new Date(a.date));
    
    return sortedAppointments[0];
  };

  const getNextAppointment = () => {
    if (!appointments || appointments.length === 0) return null;
    
    const upcomingAppointments = appointments
      .filter(apt => new Date(apt.date) > new Date() && apt.status !== 'cancelled')
      .sort((a, b) => new Date(a.date) - new Date(b.date));
    
    return upcomingAppointments[0];
  };

  const lastAppointment = getLastAppointment();
  const nextAppointment = getNextAppointment();
  const age = getAge(patient.date_of_birth || patient.dateOfBirth);

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center space-x-4">
          <div className="w-16 h-16 bg-purple-100 rounded-full flex items-center justify-center">
            <span className="text-xl font-bold text-purple-600">
              {getInitials(patient.full_name || `${patient.first_name} ${patient.last_name}` || patient.name)}
            </span>
          </div>
          <div>
            <h3 className="text-xl font-semibold text-gray-900">
              {patient.full_name || `${patient.first_name} ${patient.last_name}` || patient.name}
            </h3>
            <div className="flex items-center space-x-2 text-sm text-gray-600">
              {age && (
                <span>{age} years old</span>
              )}
              {patient.gender && (
                <>
                  {age && <span>•</span>}
                  <span className="capitalize">{patient.gender}</span>
                </>
              )}
            </div>
            <div className="flex items-center space-x-1 mt-1">
              <span className={`px-2 py-1 rounded-full text-xs font-medium border ${getStatusColor(patient.status)}`}>
                {patient.status?.charAt(0).toUpperCase() + patient.status?.slice(1) || 'Active'}
              </span>
            </div>
          </div>
        </div>

        {showActions && (
          <div className="flex items-center space-x-1">
            <button
              onClick={() => onBookAppointment?.(patient)}
              className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg"
              title="Book Appointment"
            >
              <Plus className="h-4 w-4" />
            </button>
            <button
              onClick={() => onEdit?.(patient)}
              className="p-2 text-gray-600 hover:bg-gray-50 rounded-lg"
              title="Edit Patient"
            >
              <Edit className="h-4 w-4" />
            </button>
            <button
              onClick={() => onDelete?.(patient)}
              className="p-2 text-red-600 hover:bg-red-50 rounded-lg"
              title="Delete Patient"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        )}
      </div>

      {/* Contact Information */}
      <div className="space-y-2 mb-4">
        {patient.phone && (
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <Phone className="h-4 w-4" />
            <span>{patient.phone}</span>
          </div>
        )}
        
        {patient.email && (
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <Mail className="h-4 w-4" />
            <span className="truncate">{patient.email}</span>
          </div>
        )}
        
        {(patient.address || patient.city) && (
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <MapPin className="h-4 w-4 flex-shrink-0" />
            <span className="truncate">
              {patient.address && `${patient.address}, `}
              {patient.city} {patient.state} {patient.zip_code}
            </span>
          </div>
        )}
      </div>

      {/* Medical Information */}
      <div className="bg-gray-50 rounded-lg p-3 mb-4">
        <h4 className="text-sm font-medium text-gray-700 mb-2">Medical Info</h4>
        <div className="grid grid-cols-2 gap-3 text-sm">
          {patient.blood_type && (
            <div>
              <span className="text-gray-500">Blood Type:</span>
              <span className="ml-1 font-medium text-red-600">{patient.blood_type}</span>
            </div>
          )}
          
          {patient.height && (
            <div>
              <span className="text-gray-500">Height:</span>
              <span className="ml-1 font-medium">{patient.height} cm</span>
            </div>
          )}
          
          {patient.weight && (
            <div>
              <span className="text-gray-500">Weight:</span>
              <span className="ml-1 font-medium">{patient.weight} kg</span>
            </div>
          )}
          
          {patient.date_of_birth && (
            <div>
              <span className="text-gray-500">DOB:</span>
              <span className="ml-1 font-medium">{formatDate(patient.date_of_birth)}</span>
            </div>
          )}
        </div>
      </div>

      {/* Allergies */}
      {patient.allergies && patient.allergies.length > 0 && (
        <div className="mb-4">
          <div className="flex items-center space-x-2 mb-2">
            <AlertTriangle className="h-4 w-4 text-orange-500" />
            <h4 className="text-sm font-medium text-gray-700">Allergies</h4>
          </div>
          <div className="flex flex-wrap gap-1">
            {patient.allergies.slice(0, 3).map((allergy, index) => (
              <span
                key={index}
                className="px-2 py-1 bg-orange-100 text-orange-800 text-xs rounded-full"
              >
                {allergy.allergen || allergy}
              </span>
            ))}
            {patient.allergies.length > 3 && (
              <span className="px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded-full">
                +{patient.allergies.length - 3} more
              </span>
            )}
          </div>
        </div>
      )}

      {/* Current Medications */}
      {patient.current_medications && patient.current_medications.length > 0 && (
        <div className="mb-4">
          <div className="flex items-center space-x-2 mb-2">
            <Heart className="h-4 w-4 text-blue-500" />
            <h4 className="text-sm font-medium text-gray-700">Current Medications</h4>
          </div>
          <div className="space-y-1">
            {patient.current_medications.slice(0, 2).map((medication, index) => (
              <div key={index} className="text-sm text-gray-600">
                <span className="font-medium">{medication.name || medication}</span>
                {medication.dosage && (
                  <span className="text-gray-500"> - {medication.dosage}</span>
                )}
              </div>
            ))}
            {patient.current_medications.length > 2 && (
              <div className="text-sm text-gray-500">
                +{patient.current_medications.length - 2} more medications
              </div>
            )}
          </div>
        </div>
      )}

      {/* Emergency Contact */}
      {patient.emergency_contacts && patient.emergency_contacts.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-medium text-gray-700 mb-2">Emergency Contact</h4>
          {patient.emergency_contacts
            .filter(contact => contact.is_primary)
            .slice(0, 1)
            .map((contact, index) => (
              <div key={index} className="text-sm text-gray-600">
                <div className="font-medium">{contact.name}</div>
                <div className="flex items-center space-x-4">
                  <span>{contact.relationship}</span>
                  {contact.phone && (
                    <span className="flex items-center space-x-1">
                      <Phone className="h-3 w-3" />
                      <span>{contact.phone}</span>
                    </span>
                  )}
                </div>
              </div>
            ))}
        </div>
      )}

      {/* Insurance Information */}
      {patient.insurance && (
        <div className="mb-4">
          <h4 className="text-sm font-medium text-gray-700 mb-2">Insurance</h4>
          <div className="text-sm text-gray-600">
            <div className="font-medium capitalize">
              {patient.insurance.provider?.replace(/_/g, ' ')}
            </div>
            {patient.insurance.policy_number && (
              <div>Policy: {patient.insurance.policy_number}</div>
            )}
          </div>
        </div>
      )}

      {/* Appointment History */}
      <div className="bg-blue-50 rounded-lg p-3 mb-4">
        <div className="flex items-center justify-between mb-2">
          <h4 className="text-sm font-medium text-blue-900">Appointments</h4>
          <span className="text-sm text-blue-700 font-medium">
            {appointments?.length || 0} total
          </span>
        </div>
        
        <div className="space-y-2 text-sm">
          {nextAppointment && (
            <div className="flex items-center space-x-2 text-green-700">
              <Calendar className="h-3 w-3" />
              <span>Next: {formatDate(nextAppointment.date)} at {nextAppointment.time}</span>
            </div>
          )}
          
          {lastAppointment && (
            <div className="flex items-center space-x-2 text-blue-700">
              <Clock className="h-3 w-3" />
              <span>Last: {formatDate(lastAppointment.date)}</span>
            </div>
          )}
          
          {!nextAppointment && !lastAppointment && (
            <div className="text-gray-500 text-center py-2">
              No appointment history
            </div>
          )}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex space-x-2">
        <button 
          onClick={() => onBookAppointment?.(patient)}
          className="flex-1 bg-blue-50 text-blue-600 px-3 py-2 rounded-lg text-sm font-medium hover:bg-blue-100 flex items-center justify-center space-x-1 transition-colors"
        >
          <Calendar className="h-4 w-4" />
          <span>Book</span>
        </button>
        <button 
          onClick={() => onViewHistory?.(patient)}
          className="flex-1 bg-gray-50 text-gray-600 px-3 py-2 rounded-lg text-sm font-medium hover:bg-gray-100 flex items-center justify-center space-x-1 transition-colors"
        >
          <Users className="h-4 w-4" />
          <span>History</span>
        </button>
      </div>

      {/* Footer */}
      <div className="mt-4 pt-3 border-t border-gray-200">
        <div className="flex items-center justify-between text-xs text-gray-500">
          <span>
            Patient ID: {patient.patient_id || patient.id}
          </span>
          {patient.created_at && (
            <span>
              Registered: {formatDate(patient.created_at)}
            </span>
          )}
        </div>
      </div>
    </div>
  );
};

export default PatientCard;