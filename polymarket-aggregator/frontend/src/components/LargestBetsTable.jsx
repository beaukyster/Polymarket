/**
 * Component to display largest recent bets in a table
 */
import React, { useState } from 'react';
import { useLargestBets } from '../hooks/useBetHistory';
import FilterControls from './FilterControls';
import MarketDetailModal from './MarketDetailModal';
import { formatUSD, formatTimeAgo, truncateText } from '../utils/formatters';
import { OUTCOME_COLORS, OUTCOME_BG_COLORS } from '../utils/constants';
import clsx from 'clsx';

export default function LargestBetsTable() {
  const [period, setPeriod] = useState('24h');
  const [minSize, setMinSize] = useState(1000);
  const [outcome, setOutcome] = useState(null);
  const [selectedMarket, setSelectedMarket] = useState(null);

  const { data, isLoading, error } = useLargestBets({
    period,
    min_size: minSize,
    outcome,
    limit: 100,
  });

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <p className="text-red-800">Error loading bets: {error.message}</p>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          Largest Recent Bets
        </h2>
        <p className="text-gray-600">
          Track the biggest bets across all Polymarket markets
        </p>
      </div>

      <FilterControls
        period={period}
        onPeriodChange={setPeriod}
        minSize={minSize}
        onMinSizeChange={setMinSize}
        outcome={outcome}
        onOutcomeChange={setOutcome}
        showBetSizeFilter
        showOutcomeFilter
      />

      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-polymarket-blue"></div>
        </div>
      ) : (
        <>
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Market
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Bet Size
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Outcome
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Time
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {data?.results?.map((bet) => (
                    <tr key={bet.id} className="hover:bg-gray-50 transition-colors">
                      <td className="px-6 py-4">
                        <button
                          onClick={() => setSelectedMarket(bet.market_id)}
                          className="text-left hover:text-polymarket-blue transition-colors"
                          title={bet.market_question_full}
                        >
                          <div className="text-sm font-medium text-gray-900">
                            {truncateText(bet.market_question, 80)}
                          </div>
                          {bet.trader_address && (
                            <div className="text-xs text-gray-500 mt-1">
                              {bet.trader_address.substring(0, 6)}...
                              {bet.trader_address.substring(bet.trader_address.length - 4)}
                            </div>
                          )}
                        </button>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="text-sm font-bold text-gray-900">
                          {formatUSD(bet.bet_size_usd)}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className={clsx(
                            'px-3 py-1 inline-flex text-xs leading-5 font-semibold rounded-full',
                            OUTCOME_BG_COLORS[bet.outcome],
                            OUTCOME_COLORS[bet.outcome]
                          )}
                        >
                          {bet.outcome}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {formatTimeAgo(bet.timestamp)}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm">
                        {bet.polymarket_url && (
                          <a
                            href={bet.polymarket_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-polymarket-blue hover:text-blue-700 font-medium"
                          >
                            View Market →
                          </a>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {data?.results?.length === 0 && (
            <div className="text-center py-12 bg-white rounded-lg shadow">
              <p className="text-gray-500">No bets found matching your filters</p>
            </div>
          )}

          {data?.total > 0 && (
            <div className="mt-4 text-sm text-gray-600">
              Showing {data.results.length} bet{data.results.length !== 1 ? 's' : ''}
            </div>
          )}
        </>
      )}

      {selectedMarket && (
        <MarketDetailModal
          marketId={selectedMarket}
          onClose={() => setSelectedMarket(null)}
        />
      )}
    </div>
  );
}
