import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

const client = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

// Attach JWT token automatically
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('kiranaai_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Handle 401 globally
client.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('kiranaai_token');
      localStorage.removeItem('kiranaai_user');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export default client;
