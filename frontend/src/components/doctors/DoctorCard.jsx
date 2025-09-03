// components/doctors/DoctorCard.jsx
import React from 'react';
import { 
  UserCheck, 
  Calendar, 
  Clock, 
  Users,
  Star,
  MapPin,
  Phone,
  Mail,
  Award,
  Edit,
  Trash2,
  CheckCircle,
  XCircle
} from 'lucide-react';

const DoctorCard = ({ 
  doctor, 
  onEdit, 
  onDelete, 
  onToggleAvailability,
  showActions = true,
  showStats = true 
}) => {
  const getAvailabilityColor = (available) => {
    return available 
      ? 'bg-green-100 text-green-800 border-green-200'
      : 'bg-red-100 text-red-800 border-red-200';
  };

  const getAvailabilityIcon = (available) => {
    return available 
      ? <CheckCircle className="h-4 w-4 text-green-500" />
      : <XCircle className="h-4 w-4 text-red-500" />;
  };

  const formatSpecialty = (specialty) => {
    return specialty
      ?.replace(/_/g, ' ')
      ?.split(' ')
      ?.map(word => word.charAt(0).toUpperCase() + word.slice(1))
      ?.join(' ') || 'General Medicine';
  };

  const renderRating = (rating) => {
    if (!rating) return null;
    
    const fullStars = Math.floor(rating);
    const hasHalfStar = rating % 1 !== 0;
    const emptyStars = 5 - fullStars - (hasHalfStar ? 1 : 0);

    return (
      <div className="flex items-center space-x-1">
        {[...Array(fullStars)].map((_, i) => (
          <Star key={i} className="h-4 w-4 text-yellow-400 fill-current" />
        ))}
        {hasHalfStar && (
          <Star className="h-4 w-4 text-yellow-400 fill-current opacity-50" />
        )}
        {[...Array(emptyStars)].map((_, i) => (
          <Star key={i} className="h-4 w-4 text-gray-300" />
        ))}
        <span className="text-sm text-gray-600 ml-1">
          ({rating.toFixed(1)})
        </span>
      </div>
    );
  };

  const getInitials = (name) => {
    return name
      ?.split(' ')
      ?.map(n => n.charAt(0))
      ?.join('')
      ?.toUpperCase()
      ?.slice(0, 2) || 'DR';
  };

  const getWorkingToday = () => {
    const today = new Date().toLocaleDateString('en-US', { weekday: 'long' }).toLowerCase();
    const todaySchedule = doctor.working_hours?.find(h => h.day === today);
    
    if (!todaySchedule || !todaySchedule.is_working) {
      return 'Not working today';
    }
    
    return `${todaySchedule.start_time} - ${todaySchedule.end_time}`;
  };

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition-all duration-200">
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center space-x-4">
          <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center">
            <span className="text-xl font-bold text-blue-600">
              {getInitials(doctor.full_name || `${doctor.first_name} ${doctor.last_name}`)}
            </span>
          </div>
          <div>
            <h3 className="text-xl font-semibold text-gray-900">
              {doctor.title || 'Dr.'} {doctor.last_name || doctor.name}
            </h3>
            <p className="text-gray-600">
              {formatSpecialty(doctor.primary_specialty || doctor.specialty)}
            </p>
            <div className="flex items-center space-x-1 mt-1">
              {getAvailabilityIcon(doctor.available)}
              <span className={`px-2 py-1 rounded-full text-xs font-medium border ${getAvailabilityColor(doctor.available)}`}>
                {doctor.available ? 'Available' : 'Unavailable'}
              </span>
            </div>
          </div>
        </div>

        {showActions && (
          <div className="flex items-center space-x-1">
            <button
              onClick={() => onToggleAvailability?.(doctor)}
              className={`p-2 rounded-lg ${doctor.available ? 'text-red-600 hover:bg-red-50' : 'text-green-600 hover:bg-green-50'}`}
              title={doctor.available ? 'Mark Unavailable' : 'Mark Available'}
            >
              {doctor.available ? <XCircle className="h-4 w-4" /> : <CheckCircle className="h-4 w-4" />}
            </button>
            <button
              onClick={() => onEdit?.(doctor)}
              className="p-2 text-gray-600 hover:bg-gray-50 rounded-lg"
              title="Edit Doctor"
            >
              <Edit className="h-4 w-4" />
            </button>
            <button
              onClick={() => onDelete?.(doctor)}
              className="p-2 text-red-600 hover:bg-red-50 rounded-lg"
              title="Delete Doctor"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        )}
      </div>

      {/* Contact Information */}
      <div className="space-y-2 mb-4">
        {doctor.phone && (
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <Phone className="h-4 w-4" />
            <span>{doctor.phone}</span>
          </div>
        )}
        
        {doctor.email && (
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <Mail className="h-4 w-4" />
            <span className="truncate">{doctor.email}</span>
          </div>
        )}
        
        {(doctor.office_address || doctor.office_city) && (
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <MapPin className="h-4 w-4 flex-shrink-0" />
            <span className="truncate">
              {doctor.office_address && `${doctor.office_address}, `}
              {doctor.office_city} {doctor.office_state}
            </span>
          </div>
        )}
      </div>

      {/* Experience and Rating */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-4">
          {doctor.years_of_experience && (
            <div className="flex items-center space-x-1 text-sm text-gray-600">
              <Award className="h-4 w-4" />
              <span>{doctor.years_of_experience} years exp.</span>
            </div>
          )}
          
          {doctor.consultation_fee && (
            <div className="text-sm text-gray-600">
              <span className="font-medium">${doctor.consultation_fee}</span>
              <span className="text-gray-500"> /visit</span>
            </div>
          )}
        </div>

        {doctor.average_rating && renderRating(doctor.average_rating)}
      </div>

      {/* Today's Schedule */}
      <div className="bg-gray-50 rounded-lg p-3 mb-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Clock className="h-4 w-4 text-gray-500" />
            <span className="text-sm font-medium text-gray-700">Today's Schedule</span>
          </div>
          <span className="text-sm text-gray-600">
            {getWorkingToday()}
          </span>
        </div>
      </div>

      {/* Statistics */}
      {showStats && (
        <div className="grid grid-cols-3 gap-4 mb-4">
          <div className="text-center">
            <div className="text-lg font-semibold text-blue-600">
              {doctor.total_appointments || 0}
            </div>
            <div className="text-xs text-gray-500">Total Appointments</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-semibold text-green-600">
              {doctor.total_patients || 0}
            </div>
            <div className="text-xs text-gray-500">Patients</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-semibold text-purple-600">
              {doctor.total_reviews || 0}
            </div>
            <div className="text-xs text-gray-500">Reviews</div>
          </div>
        </div>
      )}

      {/* Subspecialties */}
      {doctor.subspecialties && doctor.subspecialties.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-medium text-gray-700 mb-2">Subspecialties:</h4>
          <div className="flex flex-wrap gap-1">
            {doctor.subspecialties.slice(0, 3).map((specialty, index) => (
              <span
                key={index}
                className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full"
              >
                {formatSpecialty(specialty)}
              </span>
            ))}
            {doctor.subspecialties.length > 3 && (
              <span className="px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded-full">
                +{doctor.subspecialties.length - 3} more
              </span>
            )}
          </div>
        </div>
      )}

      {/* Hospital Affiliations */}
      {doctor.hospital_affiliations && doctor.hospital_affiliations.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-medium text-gray-700 mb-2">Hospital Affiliations:</h4>
          <div className="text-sm text-gray-600">
            {doctor.hospital_affiliations.slice(0, 2).join(', ')}
            {doctor.hospital_affiliations.length > 2 && (
              <span className="text-gray-500"> and {doctor.hospital_affiliations.length - 2} more</span>
            )}
          </div>
        </div>
      )}

      {/* Languages */}
      {doctor.languages_spoken && doctor.languages_spoken.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-medium text-gray-700 mb-1">Languages:</h4>
          <div className="text-sm text-gray-600">
            {doctor.languages_spoken.map(lang => lang.language || lang).join(', ')}
          </div>
        </div>
      )}

      {/* Biography Preview */}
      {doctor.biography && (
        <div className="mb-4">
          <h4 className="text-sm font-medium text-gray-700 mb-1">About:</h4>
          <p className="text-sm text-gray-600 line-clamp-2">
            {doctor.biography.length > 100 
              ? `${doctor.biography.substring(0, 100)}...` 
              : doctor.biography
            }
          </p>
        </div>
      )}

      {/* Action Buttons */}
      <div className="flex space-x-2 pt-4 border-t border-gray-200">
        <button className="flex-1 bg-blue-50 text-blue-600 px-3 py-2 rounded-lg text-sm font-medium hover:bg-blue-100 flex items-center justify-center space-x-1 transition-colors">
          <Calendar className="h-4 w-4" />
          <span>Book Appointment</span>
        </button>
        <button className="flex-1 bg-gray-50 text-gray-600 px-3 py-2 rounded-lg text-sm font-medium hover:bg-gray-100 flex items-center justify-center space-x-1 transition-colors">
          <Users className="h-4 w-4" />
          <span>View Profile</span>
        </button>
      </div>

      {/* Status Indicator */}
      <div className="mt-3 pt-3 border-t border-gray-200">
        <div className="flex items-center justify-between text-xs text-gray-500">
          <span>
            Status: {doctor.status?.charAt(0).toUpperCase() + doctor.status?.slice(1) || 'Active'}
          </span>
          <span>
            ID: {doctor.doctor_id || doctor.id}
          </span>
        </div>
      </div>
    </div>
  );
};

export default DoctorCard;