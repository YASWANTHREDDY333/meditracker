import api from './axios';

export const scheduleAPI = {
  getToday: async () => {
    const response = await api.get('/schedule/today');
    return response.data;
  },

  getUpcoming: async (days = 7) => {
    const response = await api.get(`/schedule/upcoming?days=${days}`);
    return response.data;
  },

  markAsTaken: async (scheduleId) => {
    const response = await api.put(`/schedule/${scheduleId}/mark-taken`);
    return response.data;
  },

  create: async (scheduleData) => {
    const response = await api.post('/schedule', scheduleData);
    return response.data;
  },
};
