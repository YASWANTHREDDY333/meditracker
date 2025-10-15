import api from './axios';

export const trackingAPI = {
  getHistory: async (days = 30) => {
    const response = await api.get(`/tracking?days=${days}`);
    return response.data;
  },

  create: async (trackingData) => {
    const response = await api.post('/tracking', trackingData);
    return response.data;
  },

  getStats: async (days = 30) => {
    const response = await api.get(`/tracking/stats?days=${days}`);
    return response.data;
  },
};
