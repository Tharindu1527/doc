import { useState, useEffect, useCallback } from 'react';
import { apiService } from '../services/api';

export const useAppointments = () => {
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchAppointments = useCallback(async (params = {}) => {
    try {
      setLoading(true);
      setError(null);
      const data = await apiService.getAppointments(params);
      setAppointments(data);
    } catch (err) {
      setError(err.message);
      console.error('Failed to fetch appointments:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const createAppointment = useCallback(async (appointmentData) => {
    try {
      setError(null);
      const response = await apiService.createAppointment(appointmentData);
      if (response.success) {
        setAppointments(prev => [...prev, response.appointment]);
        return { success: true, appointment: response.appointment };
      } else {
        setError(response.error);
        return { success: false, error: response.error };
      }
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  const updateAppointment = useCallback(async (id, updateData) => {
    try {
      setError(null);
      const response = await apiService.updateAppointment(id, updateData);
      if (response.success) {
        setAppointments(prev => 
          prev.map(apt => apt._id === id ? response.appointment : apt)
        );
        return { success: true, appointment: response.appointment };
      } else {
        setError(response.error);
        return { success: false, error: response.error };
      }
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  const deleteAppointment = useCallback(async (id) => {
    try {
      setError(null);
      await apiService.deleteAppointment(id);
      setAppointments(prev => prev.filter(apt => apt._id !== id));
      return { success: true };
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  const confirmAppointment = useCallback(async (id) => {
    return updateAppointment(id, { status: 'confirmed' });
  }, [updateAppointment]);

  const cancelAppointment = useCallback(async (id, reason = '') => {
    try {
      setError(null);
      const response = await apiService.cancelAppointment(id, reason);
      if (response.success) {
        setAppointments(prev => 
          prev.map(apt => apt._id === id ? response.appointment : apt)
        );
        return { success: true };
      } else {
        setError(response.error);
        return { success: false, error: response.error };
      }
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  useEffect(() => {
    fetchAppointments();
  }, [fetchAppointments]);

  return {
    appointments,
    loading,
    error,
    fetchAppointments,
    createAppointment,
    updateAppointment,
    deleteAppointment,
    confirmAppointment,
    cancelAppointment
  };
};