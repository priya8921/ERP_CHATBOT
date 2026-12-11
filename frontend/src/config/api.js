// API Configuration
// In development, Vite proxy handles /api routes
// In production, use full backend URL
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const isDevelopment = import.meta.env.DEV;

export const getApiUrl = (path) => {
  // If path already starts with http, return as-is
  if (path.startsWith('http')) {
    return path;
  }
  
  // In development, use relative paths so Vite proxy can handle them
  if (isDevelopment && path.startsWith('/api')) {
    return path;
  }
  
  // In production or if API_BASE_URL is explicitly set, use full URL
  if (path.startsWith('/api')) {
    return `${API_BASE_URL}${path}`;
  }
  
  // Otherwise, assume it's a relative path
  return path;
};

export default API_BASE_URL;

