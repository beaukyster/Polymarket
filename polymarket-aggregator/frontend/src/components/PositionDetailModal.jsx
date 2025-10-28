import React, { useState, useEffect } from 'react';
import { formatCurrency, formatPercent } from '../utils/formatters';

export default function PositionDetailModal({ position, onClose }) {
  const [market, setMarket] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadMarket() {
      try {
        const response = await fetch(`http://localhost:8000/api/markets/${position.market_id}`);
        if (response.ok) {
          const data = await response.json();
          setMarket(data);
        }
      } catch (error) {
        console.error('Failed to load market:', error);
      } finally {
        setLoading(false);
      }
    }

    loadMarket();
  }, [position.market_id]);

  const pnl = position.status === 'OPEN' ? (position.unrealized_pnl || 0) : (position.realized_pnl || 0);
  const pnlPct = position.status === 'OPEN' ? (position.unrealized_pnl_pct || 0) : (position.realized_pnl_pct || 0);
  const pnlColor = pnl >= 0 ? 'text-green-600' : 'text-red-600';
  const pnlBg = pnl >= 0 ? 'bg-green-50' : 'bg-red-50';

  const priceChange = position.current_price - position.entry_price;
  const priceChangeColor = priceChange >= 0 ? 'text-green-600' : 'text-red-600';

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="sticky top-0 bg-white border-b border-gray-200 px-6 py-4 flex justify-between items-start">
          <div className="flex-1 pr-4">
            <h2 className="text-xl font-bold text-gray-900 mb-1">
              Position #{position.id}
            </h2>
            {market && (
              <p className="text-sm text-gray-600">{market.question}</p>
            )}
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Position Status */}
          <div className={`rounded-lg p-4 ${pnlBg}`}>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <div className="text-sm text-gray-600 mb-1">Status</div>
                <div className="flex items-center space-x-2">
                  <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${
                    position.status === 'OPEN'
                      ? 'bg-blue-100 text-blue-800'
                      : 'bg-gray-100 text-gray-800'
                  }`}>
                    {position.status}
                  </span>
                  <span className={`px-2 py-1 text-xs font-semibold rounded ${
                    position.side === 'YES'
                      ? 'bg-green-100 text-green-800'
                      : 'bg-red-100 text-red-800'
                  }`}>
                    {position.side}
                  </span>
                </div>
              </div>
              <div>
                <div className="text-sm text-gray-600 mb-1">
                  {position.status === 'OPEN' ? 'Unrealized' : 'Realized'} P&L
                </div>
                <div className={`text-2xl font-bold ${pnlColor}`}>
                  {formatCurrency(pnl)}
                </div>
                <div className={`text-sm ${pnlColor}`}>
                  {formatPercent(pnlPct / 100)}
                </div>
              </div>
            </div>
          </div>

          {/* Position Details Grid */}
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-gray-50 rounded-lg p-4">
              <div className="text-sm text-gray-600 mb-1">Position Size</div>
              <div className="text-lg font-semibold text-gray-900">
                {formatCurrency(position.size)}
              </div>
            </div>

            <div className="bg-gray-50 rounded-lg p-4">
              <div className="text-sm text-gray-600 mb-1">Entry Price</div>
              <div className="text-lg font-semibold text-gray-900">
                {position.entry_price.toFixed(3)}
              </div>
            </div>

            <div className="bg-gray-50 rounded-lg p-4">
              <div className="text-sm text-gray-600 mb-1">Current Price</div>
              <div className="text-lg font-semibold text-gray-900">
                {position.current_price.toFixed(3)}
                <span className={`ml-2 text-sm ${priceChangeColor}`}>
                  ({priceChange >= 0 ? '+' : ''}{priceChange.toFixed(3)})
                </span>
              </div>
            </div>

            <div className="bg-gray-50 rounded-lg p-4">
              <div className="text-sm text-gray-600 mb-1">Entry Time</div>
              <div className="text-sm font-medium text-gray-900">
                {new Date(position.entry_time).toLocaleString()}
              </div>
            </div>
          </div>

          {/* Market Information */}
          {!loading && market && (
            <div className="border-t border-gray-200 pt-4">
              <h3 className="text-sm font-medium text-gray-900 mb-3">Market Details</h3>
              <div className="bg-gray-50 rounded-lg p-4 space-y-2">
                <div>
                  <div className="text-sm text-gray-600">Question</div>
                  <div className="text-sm font-medium text-gray-900">
                    {market.question}
                  </div>
                </div>
                {market.category && (
                  <div>
                    <div className="text-sm text-gray-600">Category</div>
                    <div className="text-sm text-gray-900">
                      {market.category}
                    </div>
                  </div>
                )}
                {market.end_date && (
                  <div>
                    <div className="text-sm text-gray-600">End Date</div>
                    <div className="text-sm text-gray-900">
                      {new Date(market.end_date).toLocaleDateString()}
                    </div>
                  </div>
                )}
                {market.total_volume && (
                  <div>
                    <div className="text-sm text-gray-600">Total Volume</div>
                    <div className="text-sm font-medium text-gray-900">
                      {formatCurrency(market.total_volume)}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {loading && (
            <div className="flex items-center justify-center h-32">
              <div className="animate-spin h-8 w-8 border-4 border-blue-500 border-t-transparent rounded-full"></div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="sticky bottom-0 bg-gray-50 border-t border-gray-200 px-6 py-4 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
