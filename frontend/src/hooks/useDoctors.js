import { useState, useEffect, useCallback } from 'react';
import { apiService } from '../services/api';

export const useDoctors = () => {
  const [doctors, setDoctors] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchDoctors = useCallback(async (params = {}) => {
    try {
      setLoading(true);
      setError(null);
      const data = await apiService.getDoctors(params);
      setDoctors(data);
    } catch (err) {
      setError(err.message);
      console.error('Failed to fetch doctors:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const createDoctor = useCallback(async (doctorData) => {
    try {
      setError(null);
      const newDoctor = await apiService.createDoctor(doctorData);
      setDoctors(prev => [...prev, newDoctor]);
      return { success: true, doctor: newDoctor };
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  const updateDoctor = useCallback(async (id, updateData) => {
    try {
      setError(null);
      const updatedDoctor = await apiService.updateDoctor(id, updateData);
      setDoctors(prev => 
        prev.map(doctor => doctor._id === id ? updatedDoctor : doctor)
      );
      return { success: true, doctor: updatedDoctor };
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  const deleteDoctor = useCallback(async (id) => {
    try {
      setError(null);
      await apiService.deleteDoctor(id);
      setDoctors(prev => prev.filter(doctor => doctor._id !== id));
      return { success: true };
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  useEffect(() => {
    fetchDoctors();
  }, [fetchDoctors]);

  return {
    doctors,
    loading,
    error,
    fetchDoctors,
    createDoctor,
    updateDoctor,
    deleteDoctor
  };
};