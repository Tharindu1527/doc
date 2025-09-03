// components/appointments/AppointmentCard.jsx
import React from 'react';
import { 
  Calendar, 
  Clock, 
  User, 
  UserCheck,
  Edit,
  Trash2,
  CheckCircle,
  XCircle,
  Phone,
  Mail
} from 'lucide-react';

const AppointmentCard = ({ 
  appointment, 
  onEdit, 
  onDelete, 
  onConfirm, 
  onCancel,
  showActions = true 
}) => {
  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case 'confirmed':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'pending':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'cancelled':
        return 'bg-red-100 text-red-800 border-red-200';
      case 'completed':
        return 'bg-gray-100 text-gray-800 border-gray-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getStatusIcon = (status) => {
    switch (status?.toLowerCase()) {
      case 'confirmed':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'pending':
        return <Clock className="h-4 w-4 text-yellow-500" />;
      case 'cancelled':
        return <XCircle className="h-4 w-4 text-red-500" />;
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-gray-500" />;
      default:
        return <Clock className="h-4 w-4 text-gray-500" />;
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);

    if (date.toDateString() === today.toDateString()) {
      return 'Today';
    } else if (date.toDateString() === tomorrow.toDateString()) {
      return 'Tomorrow';
    } else {
      return date.toLocaleDateString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric'
      });
    }
  };

  const formatTime = (timeString) => {
    if (!timeString) return '';
    const [hours, minutes] = timeString.split(':');
    const hour = parseInt(hours);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const displayHour = hour % 12 || 12;
    return `${displayHour}:${minutes} ${ampm}`;
  };

  const isUpcoming = () => {
    const appointmentDate = new Date(`${appointment.date} ${appointment.time}`);
    return appointmentDate > new Date() && appointment.status !== 'cancelled';
  };

  const isPast = () => {
    const appointmentDate = new Date(`${appointment.date} ${appointment.time}`);
    return appointmentDate < new Date();
  };

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 hover:shadow-md transition-shadow">
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
            <User className="h-5 w-5 text-blue-600" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-gray-900">
              {appointment.patientName || appointment.patient_name}
            </h3>
            <div className="flex items-center space-x-1">
              {getStatusIcon(appointment.status)}
              <span className={`px-2 py-1 rounded-full text-xs font-medium border ${getStatusColor(appointment.status)}`}>
                {appointment.status?.charAt(0).toUpperCase() + appointment.status?.slice(1)}
              </span>
            </div>
          </div>
        </div>

        {showActions && (
          <div className="flex items-center space-x-1">
            {appointment.status === 'pending' && (
              <>
                <button
                  onClick={() => onConfirm?.(appointment)}
                  className="p-2 text-green-600 hover:bg-green-50 rounded-lg"
                  title="Confirm Appointment"
                >
                  <CheckCircle className="h-4 w-4" />
                </button>
                <button
                  onClick={() => onCancel?.(appointment)}
                  className="p-2 text-red-600 hover:bg-red-50 rounded-lg"
                  title="Cancel Appointment"
                >
                  <XCircle className="h-4 w-4" />
                </button>
              </>
            )}
            <button
              onClick={() => onEdit?.(appointment)}
              className="p-2 text-gray-600 hover:bg-gray-50 rounded-lg"
              title="Edit Appointment"
            >
              <Edit className="h-4 w-4" />
            </button>
            <button
              onClick={() => onDelete?.(appointment)}
              className="p-2 text-red-600 hover:bg-red-50 rounded-lg"
              title="Delete Appointment"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        )}
      </div>

      {/* Appointment Details */}
      <div className="space-y-2 mb-4">
        <div className="flex items-center space-x-2 text-sm text-gray-600">
          <UserCheck className="h-4 w-4" />
          <span>{appointment.doctor}</span>
        </div>

        <div className="flex items-center space-x-4 text-sm text-gray-600">
          <div className="flex items-center space-x-1">
            <Calendar className="h-4 w-4" />
            <span>{formatDate(appointment.date)}</span>
          </div>
          <div className="flex items-center space-x-1">
            <Clock className="h-4 w-4" />
            <span>{formatTime(appointment.time)}</span>
          </div>
        </div>

        {appointment.type && (
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <span className="w-4 h-4 flex items-center justify-center">
              📋
            </span>
            <span className="capitalize">{appointment.type}</span>
          </div>
        )}
      </div>

      {/* Contact Information */}
      {(appointment.patient_phone || appointment.patient_email) && (
        <div className="border-t pt-3 mb-4">
          <div className="flex flex-wrap gap-3 text-sm text-gray-600">
            {appointment.patient_phone && (
              <div className="flex items-center space-x-1">
                <Phone className="h-3 w-3" />
                <span>{appointment.patient_phone}</span>
              </div>
            )}
            {appointment.patient_email && (
              <div className="flex items-center space-x-1">
                <Mail className="h-3 w-3" />
                <span className="truncate">{appointment.patient_email}</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Notes */}
      {appointment.notes && (
        <div className="border-t pt-3 mb-4">
          <p className="text-sm text-gray-600">
            <strong>Notes:</strong> {appointment.notes}
          </p>
        </div>
      )}

      {/* Footer */}
      <div className="border-t pt-3">
        <div className="flex items-center justify-between text-xs text-gray-500">
          <span>
            {isUpcoming() && 'Upcoming'}
            {isPast() && 'Past'}
            {appointment.status === 'cancelled' && 'Cancelled'}
          </span>
          
          {appointment.created_at && (
            <span>
              Created: {new Date(appointment.created_at).toLocaleDateString()}
            </span>
          )}
        </div>
      </div>

      {/* Quick Actions Bar */}
      {isUpcoming() && appointment.status === 'confirmed' && (
        <div className="mt-3 pt-3 border-t">
          <div className="flex space-x-2">
            <button className="flex-1 bg-blue-50 text-blue-600 px-3 py-2 rounded-lg text-sm font-medium hover:bg-blue-100 transition-colors">
              View Details
            </button>
            <button className="flex-1 bg-gray-50 text-gray-600 px-3 py-2 rounded-lg text-sm font-medium hover:bg-gray-100 transition-colors">
              Reschedule
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default AppointmentCard;