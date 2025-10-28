import React, { useState, useEffect } from 'react';
import { fetchTradingConfig, enableTrading, disableTrading } from '../utils/api';

export default function TradingControls() {
  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [toggling, setToggling] = useState(false);

  useEffect(() => {
    loadConfig();
    const interval = setInterval(loadConfig, 10000); // Refresh every 10s
    return () => clearInterval(interval);
  }, []);

  async function loadConfig() {
    try {
      const data = await fetchTradingConfig();
      setConfig(data);
    } catch (error) {
      console.error('Failed to load config:', error);
    } finally {
      setLoading(false);
    }
  }

  async function handleToggle() {
    setToggling(true);
    try {
      if (config.enabled) {
        await disableTrading();
      } else {
        await enableTrading();
      }
      await loadConfig();
    } catch (error) {
      console.error('Failed to toggle trading:', error);
      alert('Failed to toggle trading: ' + error.message);
    } finally {
      setToggling(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center space-x-4 p-4 bg-gray-100 rounded-lg">
        <div className="animate-spin h-5 w-5 border-2 border-blue-500 border-t-transparent rounded-full"></div>
        <span className="text-sm text-gray-600">Loading configuration...</span>
      </div>
    );
  }

  return (
    <div className="flex items-center justify-between p-4 bg-gray-100 rounded-lg">
      <div className="flex items-center space-x-6">
        {/* Status Indicator */}
        <div className="flex items-center space-x-2">
          <div className={`h-3 w-3 rounded-full ${
            config.enabled ? 'bg-green-500 animate-pulse' : 'bg-red-500'
          }`}></div>
          <span className="text-sm font-medium text-gray-700">
            {config.enabled ? 'Trading Active' : 'Trading Disabled'}
          </span>
        </div>

        {/* Key Config Items */}
        <div className="hidden md:flex items-center space-x-4 text-xs text-gray-600">
          <div>
            <span className="font-medium">Mode:</span> {config.paper_trading ? 'Paper' : 'Live'}
          </div>
          <div>
            <span className="font-medium">Max Position:</span> ${config.max_position_size.toLocaleString()}
          </div>
          <div>
            <span className="font-medium">Min Whale WR:</span> {(config.min_whale_win_rate * 100).toFixed(0)}%
          </div>
          <div>
            <span className="font-medium">Take Profit:</span> +{config.take_profit_pct}%
          </div>
          <div>
            <span className="font-medium">Stop Loss:</span> -{config.stop_loss_pct}%
          </div>
        </div>
      </div>

      {/* Toggle Button */}
      <button
        onClick={handleToggle}
        disabled={toggling}
        className={`px-6 py-2 rounded-lg font-medium text-sm transition-all ${
          config.enabled
            ? 'bg-red-600 hover:bg-red-700 text-white'
            : 'bg-green-600 hover:bg-green-700 text-white'
        } ${toggling ? 'opacity-50 cursor-not-allowed' : ''}`}
      >
        {toggling ? (
          <span className="flex items-center">
            <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            {config.enabled ? 'Disabling...' : 'Enabling...'}
          </span>
        ) : (
          config.enabled ? '🛑 Disable Trading' : '▶️ Enable Trading'
        )}
      </button>
    </div>
  );
}
