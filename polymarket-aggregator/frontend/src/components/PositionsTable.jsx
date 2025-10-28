import React, { useState, useEffect } from 'react';
import { fetchPaperPositions } from '../utils/api';
import { formatCurrency, formatPercent } from '../utils/formatters';
import PositionDetailModal from './PositionDetailModal';

export default function PositionsTable() {
  const [positions, setPositions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('OPEN');
  const [selectedPosition, setSelectedPosition] = useState(null);

  useEffect(() => {
    loadPositions();
    const interval = setInterval(loadPositions, 30000);
    return () => clearInterval(interval);
  }, [statusFilter]);

  async function loadPositions() {
    try {
      const data = await fetchPaperPositions({ status: statusFilter });
      setPositions(data.positions || []);
    } catch (error) {
      console.error('Failed to load positions:', error);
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
          <label className="text-sm font-medium text-gray-700">Status:</label>
          <div className="flex space-x-2">
            {['OPEN', 'CLOSED'].map((status) => (
              <button
                key={status}
                onClick={() => setStatusFilter(status)}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  statusFilter === status
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                {status}
              </button>
            ))}
          </div>
          <span className="text-sm text-gray-600">
            {positions.length} position{positions.length !== 1 ? 's' : ''}
          </span>
        </div>
      </div>

      {/* Positions Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">ID</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Market</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Side</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Size</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Entry</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Current</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">P&L</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Time</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {positions.length === 0 ? (
              <tr>
                <td colSpan="8" className="px-6 py-8 text-center text-gray-500">
                  No {statusFilter.toLowerCase()} positions
                </td>
              </tr>
            ) : (
              positions.map((position) => {
                const pnl = position.status === 'OPEN' ? position.unrealized_pnl : position.realized_pnl;
                const pnlPct = position.status === 'OPEN' ? position.unrealized_pnl_pct : position.realized_pnl_pct;
                const pnlColor = pnl >= 0 ? 'text-green-600' : 'text-red-600';
                const pnlBg = pnl >= 0 ? 'bg-green-50' : 'bg-red-50';

                return (
                  <tr
                    key={position.id}
                    className="hover:bg-gray-50 cursor-pointer transition-colors"
                    onClick={() => setSelectedPosition(position)}
                  >
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      #{position.id}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-900">
                      <div className="max-w-xs truncate hover:text-blue-600 transition-colors" title={position.market_id}>
                        {position.market_id}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`px-2 py-1 text-xs font-semibold rounded ${
                        position.side === 'YES'
                          ? 'bg-green-100 text-green-800'
                          : 'bg-red-100 text-red-800'
                      }`}>
                        {position.side}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {formatCurrency(position.size)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {position.entry_price.toFixed(3)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {position.current_price.toFixed(3)}
                    </td>
                    <td className={`px-6 py-4 whitespace-nowrap ${pnlBg}`}>
                      <div className={`text-sm font-semibold ${pnlColor}`}>
                        {formatCurrency(pnl)}
                      </div>
                      <div className={`text-xs ${pnlColor}`}>
                        {formatPercent(pnlPct)}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      <div>{new Date(position.entry_time).toLocaleDateString()}</div>
                      <div className="text-xs">{new Date(position.entry_time).toLocaleTimeString()}</div>
                      {position.exit_time && (
                        <div className="text-xs text-gray-400 mt-1">
                          Exit: {new Date(position.exit_time).toLocaleTimeString()}
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Position Detail Modal */}
      {selectedPosition && (
        <PositionDetailModal
          position={selectedPosition}
          onClose={() => setSelectedPosition(null)}
        />
      )}
    </div>
  );
}
