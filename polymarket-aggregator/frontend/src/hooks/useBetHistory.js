/**
 * Custom hooks for fetching bet history data
 */
import { useQuery } from '@tanstack/react-query';
import { fetchLargestBets, fetchWhales } from '../utils/api';
import { REFRESH_INTERVAL } from '../utils/constants';

/**
 * Hook to fetch largest bets
 */
export function useLargestBets(params = {}) {
  return useQuery({
    queryKey: ['largestBets', params],
    queryFn: () => fetchLargestBets(params),
    refetchInterval: REFRESH_INTERVAL,
    staleTime: 30000, // 30 seconds
  });
}

/**
 * Hook to fetch whale activity
 */
export function useWhales(params = {}) {
  return useQuery({
    queryKey: ['whales', params],
    queryFn: () => fetchWhales(params),
    refetchInterval: REFRESH_INTERVAL,
    staleTime: 60000, // 1 minute
  });
}
