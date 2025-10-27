/**
 * Application constants and configuration
 */

// API Configuration
export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
export const API_ENDPOINTS = {
  MARKETS: '/api/markets',
  MARKET_DETAIL: (id) => `/api/markets/${id}`,
  LARGEST_BETS: '/api/bets/largest',
  HIGH_VOLUME: '/api/markets/high-volume',
  WHALES: '/api/whales',
  CATEGORIES: '/api/categories',
};

// Refresh intervals
export const REFRESH_INTERVAL = parseInt(import.meta.env.VITE_REFRESH_INTERVAL) || 300000; // 5 minutes

// Time periods
export const TIME_PERIODS = [
  { value: '1h', label: '1 Hour' },
  { value: '6h', label: '6 Hours' },
  { value: '24h', label: '24 Hours' },
  { value: '7d', label: '7 Days' },
  { value: '30d', label: '30 Days' },
];

// Bet size thresholds
export const BET_SIZE_THRESHOLDS = [
  { value: 1000, label: '$1K+' },
  { value: 5000, label: '$5K+' },
  { value: 10000, label: '$10K+' },
  { value: 25000, label: '$25K+' },
  { value: 50000, label: '$50K+' },
  { value: 100000, label: '$100K+' },
];

// Volume thresholds
export const VOLUME_THRESHOLDS = [
  { value: 0, label: 'All' },
  { value: 10000, label: '$10K+' },
  { value: 50000, label: '$50K+' },
  { value: 100000, label: '$100K+' },
  { value: 500000, label: '$500K+' },
  { value: 1000000, label: '$1M+' },
];

// Color scheme
export const COLORS = {
  yes: '#10b981',
  no: '#ef4444',
  neutral: '#6b7280',
  primary: '#0066ff',
  success: '#10b981',
  danger: '#ef4444',
  warning: '#f59e0b',
};

// Outcome colors
export const OUTCOME_COLORS = {
  YES: 'text-yes',
  NO: 'text-no',
};

export const OUTCOME_BG_COLORS = {
  YES: 'bg-yes/10',
  NO: 'bg-no/10',
};
