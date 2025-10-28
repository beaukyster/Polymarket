/**
 * Formatting utilities for currency, time, and other data
 */
import { formatDistanceToNow, format, parseISO } from 'date-fns';

/**
 * Format USD amount with appropriate suffix
 * @param {number} amount - Dollar amount
 * @returns {string} Formatted string (e.g., "$1.2M", "$1,234.56")
 */
export function formatUSD(amount) {
  if (amount == null) return '$0.00';

  if (amount >= 1_000_000) {
    return `$${(amount / 1_000_000).toFixed(1)}M`;
  } else if (amount >= 1_000) {
    return `$${(amount / 1_000).toFixed(1)}K`;
  } else {
    return `$${amount.toFixed(2)}`;
  }
}

/**
 * Format USD amount with thousands separators
 * @param {number} amount - Dollar amount
 * @returns {string} Formatted string (e.g., "$1,234.56")
 */
export function formatUSDDetailed(amount) {
  if (amount == null) return '$0.00';
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
  }).format(amount);
}

/**
 * Format timestamp as "X time ago"
 * @param {string|Date} timestamp - ISO timestamp or Date object
 * @returns {string} Human-readable string (e.g., "2 hours ago")
 */
export function formatTimeAgo(timestamp) {
  if (!timestamp) return 'Unknown';

  try {
    const date = typeof timestamp === 'string' ? parseISO(timestamp) : timestamp;
    return formatDistanceToNow(date, { addSuffix: true });
  } catch (error) {
    return 'Unknown';
  }
}

/**
 * Format date to readable string
 * @param {string|Date} date - ISO date or Date object
 * @returns {string} Formatted date (e.g., "Jan 15, 2024")
 */
export function formatDate(date) {
  if (!date) return 'Unknown';

  try {
    const dateObj = typeof date === 'string' ? parseISO(date) : date;
    return format(dateObj, 'MMM d, yyyy');
  } catch (error) {
    return 'Unknown';
  }
}

/**
 * Format date and time
 * @param {string|Date} date - ISO date or Date object
 * @returns {string} Formatted date and time (e.g., "Jan 15, 2024 3:45 PM")
 */
export function formatDateTime(date) {
  if (!date) return 'Unknown';

  try {
    const dateObj = typeof date === 'string' ? parseISO(date) : date;
    return format(dateObj, 'MMM d, yyyy h:mm a');
  } catch (error) {
    return 'Unknown';
  }
}

/**
 * Format percentage
 * @param {number} value - Percentage value
 * @param {number} decimals - Number of decimal places
 * @returns {string} Formatted percentage (e.g., "+12.5%")
 */
export function formatPercentage(value, decimals = 1) {
  if (value == null) return 'N/A';

  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(decimals)}%`;
}

/**
 * Format price (0-1 range to percentage)
 * @param {number} price - Price between 0 and 1
 * @returns {string} Formatted percentage (e.g., "65.2%")
 */
export function formatPrice(price) {
  if (price == null) return 'N/A';
  return `${(price * 100).toFixed(1)}%`;
}

/**
 * Truncate text with ellipsis
 * @param {string} text - Text to truncate
 * @param {number} maxLength - Maximum length
 * @returns {string} Truncated text
 */
export function truncateText(text, maxLength = 100) {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength - 3) + '...';
}

/**
 * Format address for display
 * @param {string} address - Wallet address
 * @returns {string} Shortened address (e.g., "0x1234...5678")
 */
export function formatAddress(address) {
  if (!address) return 'Unknown';
  if (address.length < 10) return address;
  return `${address.substring(0, 6)}...${address.substring(address.length - 4)}`;
}

/**
 * Format large number with appropriate suffix
 * @param {number} num - Number to format
 * @returns {string} Formatted number (e.g., "1.2K", "3.5M")
 */
export function formatNumber(num) {
  if (num == null) return '0';

  if (num >= 1_000_000) {
    return `${(num / 1_000_000).toFixed(1)}M`;
  } else if (num >= 1_000) {
    return `${(num / 1_000).toFixed(1)}K`;
  } else {
    return num.toString();
  }
}

// Aliases for consistency across components
export const formatCurrency = formatUSD;
export const formatPercent = formatPercentage;
