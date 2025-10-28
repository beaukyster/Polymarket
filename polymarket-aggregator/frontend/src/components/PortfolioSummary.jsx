import React, { useState, useEffect } from 'react';
import { fetchPaperPortfolio, fetchPerformanceStats } from '../utils/api';
import { formatCurrency, formatPercent } from '../utils/formatters';

export default function PortfolioSummary() {
  const [portfolio, setPortfolio] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [statsDays, setStatsDays] = useState(7);

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, [statsDays]);

  async function loadData() {
    try {
      const [portfolioData, statsData] = await Promise.all([
        fetchPaperPortfolio(),
        fetchPerformanceStats(statsDays)
      ]);
      setPortfolio(portfolioData);
      setStats(statsData);
    } catch (error) {
      console.error('Failed to load portfolio:', error);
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

  const pnlColor = portfolio.total_pnl >= 0 ? 'text-green-600' : 'text-red-600';
  const pnlBg = portfolio.total_pnl >= 0 ? 'bg-green-50' : 'bg-red-50';

  return (
    <div className="space-y-6">
      {/* Main Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Current Capital */}
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-sm font-medium text-gray-600 mb-1">Current Capital</div>
          <div className="text-3xl font-bold text-gray-900">
            {formatCurrency(portfolio.current_capital)}
          </div>
          <div className="mt-2 text-xs text-gray-500">
            Initial: {formatCurrency(portfolio.initial_capital)}
          </div>
        </div>

        {/* Total P&L */}
        <div className={`rounded-lg shadow p-6 ${pnlBg}`}>
          <div className="text-sm font-medium text-gray-600 mb-1">Total P&L</div>
          <div className={`text-3xl font-bold ${pnlColor}`}>
            {formatCurrency(portfolio.total_pnl)}
          </div>
          <div className={`mt-2 text-lg font-medium ${pnlColor}`}>
            {formatPercent(portfolio.total_pnl_pct)}
          </div>
        </div>

        {/* Available Capital */}
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-sm font-medium text-gray-600 mb-1">Available</div>
          <div className="text-3xl font-bold text-gray-900">
            {formatCurrency(portfolio.available_capital)}
          </div>
          <div className="mt-2 text-xs text-gray-500">
            Invested: {formatCurrency(portfolio.invested_capital)}
          </div>
        </div>

        {/* Win Rate */}
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-sm font-medium text-gray-600 mb-1">Win Rate</div>
          <div className="text-3xl font-bold text-gray-900">
            {portfolio.win_rate.toFixed(1)}%
          </div>
          <div className="mt-2 text-xs text-gray-500">
            {portfolio.winning_positions}W / {portfolio.losing_positions}L
          </div>
        </div>
      </div>

      {/* Positions Overview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-sm font-medium text-gray-600 mb-1">Open Positions</div>
          <div className="text-2xl font-bold text-blue-600">
            {portfolio.open_positions}
          </div>
          <div className="mt-1 text-xs text-gray-500">
            of {portfolio.total_positions} total
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-sm font-medium text-gray-600 mb-1">Closed Positions</div>
          <div className="text-2xl font-bold text-gray-900">
            {portfolio.closed_positions}
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-sm font-medium text-gray-600 mb-1">Max Drawdown</div>
          <div className="text-2xl font-bold text-red-600">
            {portfolio.max_drawdown_pct.toFixed(2)}%
          </div>
        </div>
      </div>

      {/* Performance Stats */}
      <div className="bg-white rounded-lg shadow">
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-900">
              Performance Statistics
            </h2>
            <select
              value={statsDays}
              onChange={(e) => setStatsDays(Number(e.target.value))}
              className="px-3 py-1 border border-gray-300 rounded-md text-sm"
            >
              <option value={1}>Last 24h</option>
              <option value={7}>Last 7 days</option>
              <option value={30}>Last 30 days</option>
            </select>
          </div>
        </div>

        <div className="p-6">
          {stats && stats.total_trades > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div>
                <div className="text-sm text-gray-600 mb-1">Total Trades</div>
                <div className="text-2xl font-bold">{stats.total_trades}</div>
              </div>
              <div>
                <div className="text-sm text-gray-600 mb-1">Win Rate</div>
                <div className="text-2xl font-bold">{stats.win_rate.toFixed(1)}%</div>
                <div className="text-xs text-gray-500 mt-1">
                  {stats.winning_trades} winning trades
                </div>
              </div>
              <div>
                <div className="text-sm text-gray-600 mb-1">Total P&L</div>
                <div className={`text-2xl font-bold ${stats.total_pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {formatCurrency(stats.total_pnl)}
                </div>
              </div>
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              No closed positions in the last {statsDays} day{statsDays !== 1 ? 's' : ''}
            </div>
          )}
        </div>
      </div>

      {/* Info Box */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div className="flex">
          <div className="flex-shrink-0">
            <svg className="h-5 w-5 text-blue-400" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
            </svg>
          </div>
          <div className="ml-3">
            <h3 className="text-sm font-medium text-blue-800">
              Paper Trading Mode
            </h3>
            <div className="mt-2 text-sm text-blue-700">
              <p>
                This is a paper trading account with virtual money. All trades are simulated
                and no real funds are at risk. Enable trading to start following whale signals automatically.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
