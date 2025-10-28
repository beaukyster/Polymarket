import React, { useState } from 'react';
import PortfolioSummary from './PortfolioSummary';
import WhaleProfiles from './WhaleProfiles';
import TradingSignals from './TradingSignals';
import PositionsTable from './PositionsTable';
import TradingControls from './TradingControls';

const TABS = {
  PORTFOLIO: 'portfolio',
  WHALES: 'whales',
  SIGNALS: 'signals',
  POSITIONS: 'positions'
};

export default function TradingDashboard() {
  const [activeTab, setActiveTab] = useState(TABS.PORTFOLIO);

  return (
    <div className="bg-gray-50 min-h-screen -mt-8 -mx-4 sm:-mx-6 lg:-mx-8 px-4 sm:px-6 lg:px-8">
      {/* Trading Controls */}
      <div className="pt-6 pb-4">
        <TradingControls />
      </div>

      {/* Sub-Tabs */}
      <div className="bg-white rounded-lg shadow mb-6">
        <div className="flex space-x-4 px-6 border-b border-gray-200">
          <button
            onClick={() => setActiveTab(TABS.PORTFOLIO)}
            className={`py-4 px-2 border-b-2 font-medium text-sm transition-colors ${
              activeTab === TABS.PORTFOLIO
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            📊 Portfolio
          </button>
          <button
            onClick={() => setActiveTab(TABS.WHALES)}
            className={`py-4 px-2 border-b-2 font-medium text-sm transition-colors ${
              activeTab === TABS.WHALES
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            🐋 Whale Profiles
          </button>
          <button
            onClick={() => setActiveTab(TABS.SIGNALS)}
            className={`py-4 px-2 border-b-2 font-medium text-sm transition-colors ${
              activeTab === TABS.SIGNALS
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            📡 Signals
          </button>
          <button
            onClick={() => setActiveTab(TABS.POSITIONS)}
            className={`py-4 px-2 border-b-2 font-medium text-sm transition-colors ${
              activeTab === TABS.POSITIONS
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            💼 Positions
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="pb-8">
        {activeTab === TABS.PORTFOLIO && <PortfolioSummary />}
        {activeTab === TABS.WHALES && <WhaleProfiles />}
        {activeTab === TABS.SIGNALS && <TradingSignals />}
        {activeTab === TABS.POSITIONS && <PositionsTable />}
      </div>
    </div>
  );
}
