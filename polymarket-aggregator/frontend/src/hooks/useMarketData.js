/**
 * Custom hooks for fetching market data
 */
import { useQuery } from '@tanstack/react-query';
import {
  fetchMarkets,
  fetchMarket,
  fetchHighVolumeMarkets,
  fetchCategories,
} from '../utils/api';
import { REFRESH_INTERVAL } from '../utils/constants';

/**
 * Hook to fetch markets list
 */
export function useMarkets(params = {}) {
  return useQuery({
    queryKey: ['markets', params],
    queryFn: () => fetchMarkets(params),
    refetchInterval: REFRESH_INTERVAL,
    staleTime: 60000, // 1 minute
  });
}

/**
 * Hook to fetch single market detail
 */
export function useMarket(marketId) {
  return useQuery({
    queryKey: ['market', marketId],
    queryFn: () => fetchMarket(marketId),
    enabled: !!marketId,
    refetchInterval: REFRESH_INTERVAL,
    staleTime: 30000, // 30 seconds
  });
}

/**
 * Hook to fetch high volume markets
 */
export function useHighVolumeMarkets(params = {}) {
  return useQuery({
    queryKey: ['highVolumeMarkets', params],
    queryFn: () => fetchHighVolumeMarkets(params),
    refetchInterval: REFRESH_INTERVAL,
    staleTime: 60000,
  });
}

/**
 * Hook to fetch categories
 */
export function useCategories() {
  return useQuery({
    queryKey: ['categories'],
    queryFn: fetchCategories,
    staleTime: 300000, // 5 minutes
  });
}
