/**
 * Component to display whale (large trader) activity
 */
import React, { useState } from 'react';
import { useWhales } from '../hooks/useBetHistory';
import FilterControls from './FilterControls';
import { formatUSD, formatTimeAgo, formatPercentage } from '../utils/formatters';

export default function WhaleWatchList() {
  const [period, setPeriod] = useState('7d');
  const [minVolume, setMinVolume] = useState(50000);

  const { data, isLoading, error } = useWhales({
    period,
    min_volume: minVolume,
    limit: 100,
  });

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <p className="text-red-800">Error loading whale data: {error.message}</p>
      </div>
    );
  }

  // Filter periods for whale watch (only 7d and 30d)
  const whalePeriods = [
    { value: '7d', label: '7 Days' },
    { value: '30d', label: '30 Days' },
  ];

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          🐋 Whale Watch
        </h2>
        <p className="text-gray-600">
          Track addresses with significant trading volume ($50K+)
        </p>
      </div>

      <div className="flex flex-wrap gap-4 mb-6">
        <div className="flex flex-col">
          <label className="text-sm font-medium text-gray-700 mb-1">
            Time Period
          </label>
          <select
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-polymarket-blue focus:border-transparent"
          >
            {whalePeriods.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-col">
          <label className="text-sm font-medium text-gray-700 mb-1">
            Minimum Volume
          </label>
          <select
            value={minVolume}
            onChange={(e) => setMinVolume(parseFloat(e.target.value))}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-polymarket-blue focus:border-transparent"
          >
            <option value={50000}>$50K+</option>
            <option value={100000}>$100K+</option>
            <option value={250000}>$250K+</option>
            <option value={500000}>$500K+</option>
            <option value={1000000}>$1M+</option>
          </select>
        </div>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-polymarket-blue"></div>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {data?.results?.map((whale) => (
              <div
                key={whale.trader_address}
                className="bg-white rounded-lg shadow hover:shadow-lg transition-shadow p-6"
              >
                {/* Address Header */}
                <div className="mb-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-lg font-mono font-bold text-gray-900">
                      {whale.trader_address_short}
                    </span>
                    <span className="text-2xl">🐋</span>
                  </div>
                  <p className="text-xs text-gray-500 font-mono break-all">
                    {whale.trader_address}
                  </p>
                </div>

                {/* Total Volume */}
                <div className="mb-4 pb-4 border-b">
                  <p className="text-xs text-gray-500 mb-1">Total Volume</p>
                  <p className="text-3xl font-bold text-polymarket-blue">
                    {formatUSD(whale.total_volume)}
                  </p>
                </div>

                {/* Stats Grid */}
                <div className="grid grid-cols-2 gap-4 mb-4">
                  <div>
                    <p className="text-xs text-gray-500">Total Bets</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {whale.bet_count}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-gray-500">Markets</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {whale.markets_count}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-gray-500">Largest Bet</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {formatUSD(whale.largest_bet)}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-gray-500">Avg Bet</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {formatUSD(whale.total_volume / whale.bet_count)}
                    </p>
                  </div>
                </div>

                {/* Win Rate */}
                {whale.win_rate !== null && (
                  <div className="mb-4">
                    <p className="text-xs text-gray-500 mb-2">Win Rate</p>
                    <div className="flex items-center gap-2">
                      <div className="flex-1 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-green-500 h-2 rounded-full transition-all"
                          style={{ width: `${whale.win_rate}%` }}
                        />
                      </div>
                      <span className="text-sm font-bold text-gray-900">
                        {formatPercentage(whale.win_rate, 0)}
                      </span>
                    </div>
                  </div>
                )}

                {/* Last Activity */}
                {whale.last_activity_ago && (
                  <div className="text-xs text-gray-500">
                    Last active: {whale.last_activity_ago}
                  </div>
                )}
              </div>
            ))}
          </div>

          {data?.results?.length === 0 && (
            <div className="text-center py-12 bg-white rounded-lg shadow">
              <p className="text-gray-500">No whale activity found matching your filters</p>
            </div>
          )}

          {data?.total > 0 && (
            <div className="mt-6 text-sm text-gray-600">
              Showing {data.results.length} whale{data.results.length !== 1 ? 's' : ''}
            </div>
          )}
        </>
      )}
    </div>
  );
}
