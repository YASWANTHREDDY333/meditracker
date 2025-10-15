import api from './axios';

export const medicationsAPI = {
  getAll: async () => {
    const response = await api.get('/medications');
    return response.data;
  },

  getById: async (id) => {
    const response = await api.get(`/medications/${id}`);
    return response.data;
  },

  create: async (medicationData) => {
    const response = await api.post('/medications', medicationData);
    return response.data;
  },

  update: async (id, medicationData) => {
    const response = await api.put(`/medications/${id}`, medicationData);
    return response.data;
  },

  delete: async (id) => {
    const response = await api.delete(`/medications/${id}`);
    return response.data;
  },
};
