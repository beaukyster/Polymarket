import React, { useState, useEffect } from 'react';
import { fetchActiveSignals, executePaperTrade } from '../utils/api';
import { formatCurrency, formatPercent } from '../utils/formatters';

export default function TradingSignals() {
  const [signals, setSignals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [executing, setExecuting] = useState(null);

  useEffect(() => {
    loadSignals();
    const interval = setInterval(loadSignals, 30000);
    return () => clearInterval(interval);
  }, []);

  async function loadSignals() {
    try {
      const data = await fetchActiveSignals({ min_confidence: 0 });
      setSignals(data.signals || []);
    } catch (error) {
      console.error('Failed to load signals:', error);
    } finally {
      setLoading(false);
    }
  }

  async function handleExecute(signalId) {
    if (!confirm('Execute this trade?')) return;

    setExecuting(signalId);
    try {
      await executePaperTrade(signalId);
      alert('Trade executed successfully!');
      await loadSignals();
    } catch (error) {
      alert('Failed to execute trade: ' + error.response?.data?.detail || error.message);
    } finally {
      setExecuting(null);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin h-8 w-8 border-4 border-blue-500 border-t-transparent rounded-full"></div>
      </div>
    );
  }

  if (signals.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow p-12 text-center">
        <div className="text-gray-400 text-5xl mb-4">📡</div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">No Active Signals</h3>
        <p className="text-gray-500">
          Signals will appear here when whale traders make large bets.
          Enable trading to automatically follow high-confidence signals.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {signals.map((signal) => (
        <div key={signal.id} className="bg-white rounded-lg shadow p-6 hover:shadow-lg transition-shadow">
          <div className="flex items-start justify-between">
            <div className="flex-1">
              {/* Signal Header */}
              <div className="flex items-center space-x-3 mb-4">
                <span className="text-2xl">{signal.recommended_side === 'YES' ? '📈' : '📉'}</span>
                <div>
                  <h3 className="text-lg font-semibold text-gray-900">
                    {signal.recommended_side} Signal
                  </h3>
                  <p className="text-sm text-gray-500">
                    Signal #{signal.id} • Created {new Date(signal.created_at).toLocaleString()}
                  </p>
                </div>
              </div>

              {/* Whale Info */}
              <div className="bg-blue-50 rounded-lg p-4 mb-4">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <div className="text-xs text-gray-600">Whale Address</div>
                    <div className="font-mono text-sm font-medium">{signal.whale_address.slice(0, 10)}...</div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600">Whale Win Rate</div>
                    <div className="text-sm font-semibold text-green-600">
                      {formatPercent(signal.whale_win_rate * 100)}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600">Whale Bet Size</div>
                    <div className="text-sm font-medium">{formatCurrency(signal.whale_bet_size)}</div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600">Confidence</div>
                    <div className="text-sm font-semibold text-purple-600">
                      {(signal.confidence * 100).toFixed(0)}%
                    </div>
                  </div>
                </div>
              </div>

              {/* Trade Details */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                <div>
                  <div className="text-xs text-gray-600">Recommended Size</div>
                  <div className="text-lg font-bold text-gray-900">{formatCurrency(signal.recommended_size)}</div>
                </div>
                <div>
                  <div className="text-xs text-gray-600">Entry Price</div>
                  <div className="text-sm font-medium">{signal.target_entry_price.toFixed(3)}</div>
                </div>
                <div>
                  <div className="text-xs text-gray-600">Market</div>
                  <div className="text-sm font-medium truncate">{signal.market_id}</div>
                </div>
                <div>
                  <div className="text-xs text-gray-600">Expires</div>
                  <div className="text-sm text-orange-600">
                    {new Date(signal.expires_at).toLocaleTimeString()}
                  </div>
                </div>
              </div>

              {/* Reasoning */}
              <div className="bg-gray-50 rounded p-3 mb-4">
                <div className="text-xs text-gray-600 mb-1">Reasoning:</div>
                <p className="text-sm text-gray-700">{signal.reasoning}</p>
              </div>
            </div>

            {/* Execute Button */}
            <button
              onClick={() => handleExecute(signal.id)}
              disabled={executing === signal.id}
              className="ml-4 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {executing === signal.id ? (
                <span className="flex items-center">
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Executing...
                </span>
              ) : (
                '▶️ Execute Trade'
              )}
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
