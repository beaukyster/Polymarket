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

// ============================================================================
// WHALE FOLLOWING TRADING API
// ============================================================================

/**
 * Fetch top whale traders
 */
export async function fetchTopWhales(params = {}) {
  const { data } = await apiClient.get('/api/whales/top', { params });
  return data;
}

/**
 * Fetch active trading signals
 */
export async function fetchActiveSignals(params = {}) {
  const { data } = await apiClient.get('/api/signals/active', { params });
  return data;
}

/**
 * Fetch paper trading portfolio
 */
export async function fetchPaperPortfolio() {
  const { data } = await apiClient.get('/api/paper/portfolio');
  return data;
}

/**
 * Fetch paper trading positions
 */
export async function fetchPaperPositions(params = {}) {
  const { data } = await apiClient.get('/api/paper/positions', { params });
  return data;
}

/**
 * Fetch trading configuration
 */
export async function fetchTradingConfig() {
  const { data } = await apiClient.get('/api/trading/config');
  return data;
}

/**
 * Enable automated trading
 */
export async function enableTrading() {
  const { data } = await apiClient.post('/api/trading/enable');
  return data;
}

/**
 * Disable automated trading (KILL SWITCH)
 */
export async function disableTrading() {
  const { data } = await apiClient.post('/api/trading/disable');
  return data;
}

/**
 * Execute a paper trade from a signal
 */
export async function executePaperTrade(signalId) {
  const { data } = await apiClient.post(`/api/paper/execute/${signalId}`);
  return data;
}

/**
 * Fetch performance statistics
 */
export async function fetchPerformanceStats(days = 7) {
  const { data } = await apiClient.get('/api/stats/performance', {
    params: { days }
  });
  return data;
}

export default apiClient;
