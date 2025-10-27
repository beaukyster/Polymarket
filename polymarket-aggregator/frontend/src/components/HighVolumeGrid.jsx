/**
 * Component to display high volume markets in a grid layout
 */
import React, { useState } from 'react';
import { useHighVolumeMarkets } from '../hooks/useMarketData';
import { useCategories } from '../hooks/useMarketData';
import FilterControls from './FilterControls';
import MarketDetailModal from './MarketDetailModal';
import { formatUSD, formatPrice, formatPercentage } from '../utils/formatters';
import clsx from 'clsx';

export default function HighVolumeGrid() {
  const [period, setPeriod] = useState('24h');
  const [minVolume, setMinVolume] = useState(10000);
  const [category, setCategory] = useState(null);
  const [selectedMarket, setSelectedMarket] = useState(null);

  const { data: categoriesData } = useCategories();
  const { data, isLoading, error } = useHighVolumeMarkets({
    period,
    min_volume: minVolume,
    category,
    limit: 50,
  });

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <p className="text-red-800">Error loading markets: {error.message}</p>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          High Volume Markets
        </h2>
        <p className="text-gray-600">
          Markets with the highest trading activity
        </p>
      </div>

      <FilterControls
        period={period}
        onPeriodChange={setPeriod}
        minSize={minVolume}
        onMinSizeChange={setMinVolume}
        category={category}
        onCategoryChange={setCategory}
        categories={categoriesData?.categories || []}
        showVolumeFilter
        showCategoryFilter
      />

      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-polymarket-blue"></div>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {data?.results?.map((market) => (
              <div
                key={market.market_id}
                className="bg-white rounded-lg shadow hover:shadow-lg transition-shadow p-6 cursor-pointer"
                onClick={() => setSelectedMarket(market.market_id)}
              >
                {/* Category Badge */}
                <div className="flex items-start justify-between mb-3">
                  <span className="px-2 py-1 text-xs font-medium bg-gray-100 text-gray-700 rounded">
                    {market.category}
                  </span>
                  {market.whale_count > 0 && (
                    <span className="px-2 py-1 text-xs font-medium bg-amber-100 text-amber-800 rounded flex items-center">
                      🐋 {market.whale_count}
                    </span>
                  )}
                </div>

                {/* Market Question */}
                <h3 className="text-lg font-semibold text-gray-900 mb-4 line-clamp-3">
                  {market.question}
                </h3>

                {/* Volume */}
                <div className="mb-4">
                  <div className="flex items-baseline justify-between">
                    <span className="text-2xl font-bold text-polymarket-blue">
                      {formatUSD(market.volume)}
                    </span>
                    {market.volume_change_percent && (
                      <span
                        className={clsx(
                          'text-sm font-medium',
                          market.volume_change_percent > 0
                            ? 'text-green-600'
                            : 'text-red-600'
                        )}
                      >
                        {formatPercentage(market.volume_change_percent)}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    {period.toUpperCase()} Volume
                  </p>
                </div>

                {/* Stats Grid */}
                <div className="grid grid-cols-2 gap-4 mb-4">
                  <div>
                    <p className="text-xs text-gray-500">Total Bets</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {market.bet_count}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-gray-500">Largest Bet</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {formatUSD(market.largest_bet)}
                    </p>
                  </div>
                </div>

                {/* Current Odds */}
                <div className="border-t pt-4">
                  <p className="text-xs text-gray-500 mb-2">Current Odds</p>
                  <div className="flex justify-between items-center">
                    <div className="flex-1">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-xs font-medium text-yes">YES</span>
                        <span className="text-sm font-bold text-yes">
                          {formatPrice(market.yes_price)}
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-yes h-2 rounded-full transition-all"
                          style={{ width: `${(market.yes_price || 0) * 100}%` }}
                        />
                      </div>
                    </div>
                    <div className="w-4" />
                    <div className="flex-1">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-xs font-medium text-no">NO</span>
                        <span className="text-sm font-bold text-no">
                          {formatPrice(market.no_price)}
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-no h-2 rounded-full transition-all"
                          style={{ width: `${(market.no_price || 0) * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {data?.results?.length === 0 && (
            <div className="text-center py-12 bg-white rounded-lg shadow">
              <p className="text-gray-500">No markets found matching your filters</p>
            </div>
          )}

          {data?.total > 0 && (
            <div className="mt-6 text-sm text-gray-600">
              Showing {data.results.length} market{data.results.length !== 1 ? 's' : ''}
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
