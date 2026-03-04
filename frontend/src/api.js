import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
});

export const fetchSessions = async () => (await api.get('/sessions')).data;
export const fetchMessages = async (sessionId) => (await api.get(`/sessions/${sessionId}/messages`)).data;
export const sendChatMessage = async (payload) => (await api.post('/chat', payload)).data;
