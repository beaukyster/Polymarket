/**
 * Main App component
 */
import React, { useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import LargestBetsTable from './components/LargestBetsTable';
import HighVolumeGrid from './components/HighVolumeGrid';
import WhaleWatchList from './components/WhaleWatchList';
import TradingDashboard from './components/TradingDashboard';
import './App.css';

// Create a client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 2,
    },
  },
});

// Tab navigation options
const TABS = [
  { id: 'largest-bets', label: 'Largest Bets', icon: '💰' },
  { id: 'high-volume', label: 'High Volume', icon: '📈' },
  { id: 'whale-watch', label: 'Whale Watch', icon: '🐋' },
  { id: 'trading', label: 'Trading Bot', icon: '🤖' },
];

function App() {
  const [activeTab, setActiveTab] = useState('largest-bets');

  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-gray-100">
        {/* Header */}
        <header className="bg-white shadow-sm border-b">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-3xl font-bold text-gray-900">
                  Polymarket Bet Aggregator
                </h1>
                <p className="text-sm text-gray-600 mt-1">
                  Real-time tracking of high-stakes prediction market activity
                </p>
              </div>
              <a
                href="https://polymarket.com"
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2 bg-polymarket-blue text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium"
              >
                Visit Polymarket →
              </a>
            </div>
          </div>
        </header>

        {/* Tab Navigation */}
        <nav className="bg-white shadow-sm">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex space-x-8">
              {TABS.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`
                    py-4 px-1 border-b-2 font-medium text-sm transition-colors
                    ${
                      activeTab === tab.id
                        ? 'border-polymarket-blue text-polymarket-blue'
                        : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                    }
                  `}
                >
                  <span className="mr-2">{tab.icon}</span>
                  {tab.label}
                </button>
              ))}
            </div>
          </div>
        </nav>

        {/* Main Content */}
        <main className={activeTab === 'trading' ? '' : 'max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8'}>
          {activeTab === 'largest-bets' && <LargestBetsTable />}
          {activeTab === 'high-volume' && <HighVolumeGrid />}
          {activeTab === 'whale-watch' && <WhaleWatchList />}
          {activeTab === 'trading' && <TradingDashboard />}
        </main>

        {/* Footer */}
        <footer className="bg-white border-t mt-12">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-600">
                Data refreshes automatically every 5 minutes
              </p>
              <div className="flex items-center space-x-4 text-sm text-gray-600">
                <span>Built with React + FastAPI</span>
                <span>•</span>
                <a
                  href="https://docs.polymarket.com"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="hover:text-polymarket-blue"
                >
                  API Docs
                </a>
              </div>
            </div>
          </div>
        </footer>
      </div>
    </QueryClientProvider>
  );
}

export default App;
