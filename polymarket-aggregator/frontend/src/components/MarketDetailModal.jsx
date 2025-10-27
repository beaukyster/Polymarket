/**
 * Modal component to display detailed market information
 */
import React, { useEffect } from 'react';
import { useMarket } from '../hooks/useMarketData';
import {
  formatUSD,
  formatTimeAgo,
  formatDate,
  formatPrice,
} from '../utils/formatters';
import { OUTCOME_COLORS, OUTCOME_BG_COLORS } from '../utils/constants';
import clsx from 'clsx';

export default function MarketDetailModal({ marketId, onClose }) {
  const { data: market, isLoading, error } = useMarket(marketId);

  // Close on escape key
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [onClose]);

  if (error) {
    return (
      <ModalContainer onClose={onClose}>
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-800">Error loading market: {error.message}</p>
        </div>
      </ModalContainer>
    );
  }

  return (
    <ModalContainer onClose={onClose}>
      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-polymarket-blue"></div>
        </div>
      ) : market ? (
        <div>
          {/* Header */}
          <div className="mb-6">
            <div className="flex items-start justify-between mb-2">
              <h2 className="text-2xl font-bold text-gray-900 pr-8">
                {market.question}
              </h2>
              <button
                onClick={onClose}
                className="text-gray-400 hover:text-gray-600 text-2xl font-bold"
              >
                ×
              </button>
            </div>
            <div className="flex items-center gap-4 text-sm text-gray-600">
              <span className="px-2 py-1 bg-gray-100 rounded">
                {market.category}
              </span>
              {market.end_date && (
                <span>Ends: {formatDate(market.end_date)}</span>
              )}
              <span className={market.active ? 'text-green-600' : 'text-gray-400'}>
                {market.active ? '● Active' : '● Closed'}
              </span>
            </div>
          </div>

          {/* Current Odds */}
          <div className="bg-gray-50 rounded-lg p-6 mb-6">
            <h3 className="text-sm font-medium text-gray-700 mb-4">
              Current Market Odds
            </h3>
            <div className="grid grid-cols-2 gap-6">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-lg font-semibold text-yes">YES</span>
                  <span className="text-3xl font-bold text-yes">
                    {formatPrice(market.yes_price)}
                  </span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-3">
                  <div
                    className="bg-yes h-3 rounded-full transition-all"
                    style={{ width: `${(market.yes_price || 0) * 100}%` }}
                  />
                </div>
              </div>
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-lg font-semibold text-no">NO</span>
                  <span className="text-3xl font-bold text-no">
                    {formatPrice(market.no_price)}
                  </span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-3">
                  <div
                    className="bg-no h-3 rounded-full transition-all"
                    style={{ width: `${(market.no_price || 0) * 100}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Metrics Grid */}
          {market.metrics && Object.keys(market.metrics).length > 0 && (
            <div className="mb-6">
              <h3 className="text-sm font-medium text-gray-700 mb-4">
                Activity Metrics
              </h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {Object.entries(market.metrics).map(([period, metrics]) => (
                  <div key={period} className="bg-white border rounded-lg p-4">
                    <p className="text-xs text-gray-500 uppercase mb-2">
                      {period}
                    </p>
                    <div className="space-y-2">
                      <div>
                        <p className="text-xs text-gray-500">Volume</p>
                        <p className="text-sm font-bold text-gray-900">
                          {formatUSD(metrics.total_volume)}
                        </p>
                      </div>
                      <div>
                        <p className="text-xs text-gray-500">Bets</p>
                        <p className="text-sm font-bold text-gray-900">
                          {metrics.bet_count}
                        </p>
                      </div>
                      {metrics.whale_count > 0 && (
                        <div>
                          <p className="text-xs text-gray-500">Whales</p>
                          <p className="text-sm font-bold text-amber-600">
                            🐋 {metrics.whale_count}
                          </p>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Recent Bets */}
          <div>
            <h3 className="text-sm font-medium text-gray-700 mb-4">
              Recent Bets (Last 50)
            </h3>
            <div className="bg-white border rounded-lg overflow-hidden">
              <div className="max-h-96 overflow-y-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50 sticky top-0">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                        Size
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                        Outcome
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                        Price
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                        Time
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {market.recent_bets?.map((bet) => (
                      <tr key={bet.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900">
                          {formatUSD(bet.bet_size_usd)}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <span
                            className={clsx(
                              'px-2 py-1 text-xs font-semibold rounded',
                              OUTCOME_BG_COLORS[bet.outcome],
                              OUTCOME_COLORS[bet.outcome]
                            )}
                          >
                            {bet.outcome}
                          </span>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                          {bet.price ? formatPrice(bet.price) : 'N/A'}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                          {formatTimeAgo(bet.timestamp)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {(!market.recent_bets || market.recent_bets.length === 0) && (
                  <div className="text-center py-8 text-gray-500">
                    No recent bets available
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Footer Actions */}
          <div className="mt-6 flex justify-end gap-3">
            <button
              onClick={onClose}
              className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            >
              Close
            </button>
            {market.polymarket_url && (
              <a
                href={market.polymarket_url}
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2 bg-polymarket-blue text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                View on Polymarket →
              </a>
            )}
          </div>
        </div>
      ) : null}
    </ModalContainer>
  );
}

// Modal container component
function ModalContainer({ children, onClose }) {
  return (
    <div
      className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto p-6"
        onClick={(e) => e.stopPropagation()}
      >
        {children}
      </div>
    </div>
  );
}
