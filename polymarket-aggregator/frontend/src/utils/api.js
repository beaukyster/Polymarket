/**
 * API client for fetching data from backend
 */
import axios from 'axios';
import { API_BASE_URL } from './constants';

// Create axios instance with default config
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    throw error;
  }
);

/**
 * Fetch markets
 */
export async function fetchMarkets(params = {}) {
  const { data } = await apiClient.get('/api/markets', { params });
  return data;
}

/**
 * Fetch single market detail
 */
export async function fetchMarket(marketId) {
  const { data } = await apiClient.get(`/api/markets/${marketId}`);
  return data;
}

/**
 * Fetch largest bets
 */
export async function fetchLargestBets(params = {}) {
  const { data } = await apiClient.get('/api/bets/largest', { params });
  return data;
}

/**
 * Fetch high volume markets
 */
export async function fetchHighVolumeMarkets(params = {}) {
  const { data } = await apiClient.get('/api/markets/high-volume', { params });
  return data;
}

/**
 * Fetch whale activity
 */
export async function fetchWhales(params = {}) {
  const { data } = await apiClient.get('/api/whales', { params });
  return data;
}

/**
 * Fetch categories
 */
export async function fetchCategories() {
  const { data } = await apiClient.get('/api/categories');
  return data;
}

/**
 * Health check
 */
export async function healthCheck() {
  const { data } = await apiClient.get('/health');
  return data;
}

export default apiClient;
