/**
 * Filter controls component for various filter options
 */
import React from 'react';
import { TIME_PERIODS, BET_SIZE_THRESHOLDS, VOLUME_THRESHOLDS } from '../utils/constants';

export default function FilterControls({
  period,
  onPeriodChange,
  minSize,
  onMinSizeChange,
  outcome,
  onOutcomeChange,
  category,
  onCategoryChange,
  categories = [],
  showBetSizeFilter = false,
  showVolumeFilter = false,
  showOutcomeFilter = false,
  showCategoryFilter = false,
}) {
  return (
    <div className="flex flex-wrap gap-4 mb-6">
      {/* Time Period Filter */}
      {period !== undefined && (
        <div className="flex flex-col">
          <label className="text-sm font-medium text-gray-700 mb-1">
            Time Period
          </label>
          <select
            value={period}
            onChange={(e) => onPeriodChange?.(e.target.value)}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-polymarket-blue focus:border-transparent"
          >
            {TIME_PERIODS.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Bet Size Filter */}
      {showBetSizeFilter && (
        <div className="flex flex-col">
          <label className="text-sm font-medium text-gray-700 mb-1">
            Minimum Bet Size
          </label>
          <select
            value={minSize}
            onChange={(e) => onMinSizeChange?.(parseFloat(e.target.value))}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-polymarket-blue focus:border-transparent"
          >
            {BET_SIZE_THRESHOLDS.map((threshold) => (
              <option key={threshold.value} value={threshold.value}>
                {threshold.label}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Volume Filter */}
      {showVolumeFilter && (
        <div className="flex flex-col">
          <label className="text-sm font-medium text-gray-700 mb-1">
            Minimum Volume
          </label>
          <select
            value={minSize}
            onChange={(e) => onMinSizeChange?.(parseFloat(e.target.value))}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-polymarket-blue focus:border-transparent"
          >
            {VOLUME_THRESHOLDS.map((threshold) => (
              <option key={threshold.value} value={threshold.value}>
                {threshold.label}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Outcome Filter */}
      {showOutcomeFilter && (
        <div className="flex flex-col">
          <label className="text-sm font-medium text-gray-700 mb-1">
            Outcome
          </label>
          <select
            value={outcome || ''}
            onChange={(e) => onOutcomeChange?.(e.target.value || null)}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-polymarket-blue focus:border-transparent"
          >
            <option value="">All</option>
            <option value="YES">YES</option>
            <option value="NO">NO</option>
          </select>
        </div>
      )}

      {/* Category Filter */}
      {showCategoryFilter && categories.length > 0 && (
        <div className="flex flex-col">
          <label className="text-sm font-medium text-gray-700 mb-1">
            Category
          </label>
          <select
            value={category || ''}
            onChange={(e) => onCategoryChange?.(e.target.value || null)}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-polymarket-blue focus:border-transparent"
          >
            <option value="">All Categories</option>
            {categories.map((cat) => (
              <option key={cat.category} value={cat.category}>
                {cat.category} ({cat.market_count})
              </option>
            ))}
          </select>
        </div>
      )}
    </div>
  );
}
