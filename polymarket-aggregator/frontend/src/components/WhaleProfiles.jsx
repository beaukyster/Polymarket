import React, { useState, useEffect } from 'react';
import { fetchTopWhales } from '../utils/api';
import { formatCurrency, formatPercent } from '../utils/formatters';

const TIER_COLORS = {
  ELITE: 'bg-purple-100 text-purple-800',
  GOOD: 'bg-green-100 text-green-800',
  AVERAGE: 'bg-blue-100 text-blue-800',
  POOR: 'bg-gray-100 text-gray-800'
};

export default function WhaleProfiles() {
  const [whales, setWhales] = useState([]);
  const [loading, setLoading] = useState(true);
  const [minWinRate, setMinWinRate] = useState(0.00);

  useEffect(() => {
    loadWhales();
    const interval = setInterval(loadWhales, 60000); // Refresh every minute
    return () => clearInterval(interval);
  }, [minWinRate]);

  async function loadWhales() {
    try {
      const data = await fetchTopWhales({ min_win_rate: minWinRate, limit: 50 });
      setWhales(data.whales || []);
    } catch (error) {
      console.error('Failed to load whales:', error);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin h-8 w-8 border-4 border-blue-500 border-t-transparent rounded-full"></div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Filters */}
      <div className="bg-white rounded-lg shadow p-4">
        <div className="flex items-center space-x-4">
          <label className="text-sm font-medium text-gray-700">
            Min Win Rate:
          </label>
          <select
            value={minWinRate}
            onChange={(e) => setMinWinRate(Number(e.target.value))}
            className="px-3 py-2 border border-gray-300 rounded-md"
          >
            <option value={0.00}>All (0%+)</option>
            <option value={0.50}>Average (50%+)</option>
            <option value={0.60}>Good (60%+)</option>
            <option value={0.65}>Great (65%+)</option>
            <option value={0.70}>Elite (70%+)</option>
          </select>
          <span className="text-sm text-gray-600">
            Found {whales.length} whale{whales.length !== 1 ? 's' : ''}
          </span>
        </div>
      </div>

      {/* Whales Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Whale Address
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Tier
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Win Rate
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Total Bets
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Volume
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Net Profit
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Confidence
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {whales.length === 0 ? (
              <tr>
                <td colSpan="8" className="px-6 py-8 text-center text-gray-500">
                  No whales found matching criteria
                </td>
              </tr>
            ) : (
              whales.map((whale) => (
                <tr key={whale.trader_address} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm font-mono text-gray-900">
                      {whale.trader_address.slice(0, 10)}...
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className={`px-2 py-1 text-xs font-semibold rounded-full ${TIER_COLORS[whale.tier]}`}>
                      {whale.tier}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm font-semibold text-gray-900">
                      {formatPercent(whale.win_rate * 100)}
                    </div>
                    <div className="text-xs text-gray-500">
                      30d: {formatPercent(whale.recent_win_rate_30d * 100)}
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    {whale.total_bets}
                    <div className="text-xs text-gray-500">
                      30d: {whale.recent_bets_30d}
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    {formatCurrency(whale.total_volume)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className={`text-sm font-semibold ${whale.net_profit >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {formatCurrency(whale.net_profit)}
                    </div>
                    <div className="text-xs text-gray-500">
                      ROI: {formatPercent(whale.roi * 100)}
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      <div className="flex-1 bg-gray-200 rounded-full h-2 mr-2">
                        <div
                          className="bg-blue-600 h-2 rounded-full"
                          style={{ width: `${whale.confidence_score * 100}%` }}
                        ></div>
                      </div>
                      <span className="text-xs text-gray-600">
                        {(whale.confidence_score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {whale.is_active ? (
                      <span className="inline-flex items-center text-xs text-green-600">
                        <span className="h-2 w-2 bg-green-600 rounded-full mr-1"></span>
                        Active
                      </span>
                    ) : (
                      <span className="text-xs text-gray-500">Inactive</span>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
