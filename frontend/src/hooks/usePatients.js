import { useState, useEffect, useCallback } from 'react';
import { apiService } from '../services/api';

export const usePatients = () => {
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchPatients = useCallback(async (params = {}) => {
    try {
      setLoading(true);
      setError(null);
      const data = await apiService.getPatients(params);
      setPatients(data);
    } catch (err) {
      setError(err.message);
      console.error('Failed to fetch patients:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const createPatient = useCallback(async (patientData) => {
    try {
      setError(null);
      const newPatient = await apiService.createPatient(patientData);
      setPatients(prev => [...prev, newPatient]);
      return { success: true, patient: newPatient };
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  const updatePatient = useCallback(async (id, updateData) => {
    try {
      setError(null);
      const updatedPatient = await apiService.updatePatient(id, updateData);
      setPatients(prev => 
        prev.map(patient => patient._id === id ? updatedPatient : patient)
      );
      return { success: true, patient: updatedPatient };
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  const deletePatient = useCallback(async (id) => {
    try {
      setError(null);
      await apiService.deletePatient(id);
      setPatients(prev => prev.filter(patient => patient._id !== id));
      return { success: true };
    } catch (err) {
      const errorMessage = err.message;
      setError(errorMessage);
      return { success: false, error: errorMessage };
    }
  }, []);

  useEffect(() => {
    fetchPatients();
  }, [fetchPatients]);

  return {
    patients,
    loading,
    error,
    fetchPatients,
    createPatient,
    updatePatient,
    deletePatient
  };
};