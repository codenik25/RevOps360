import { useQuery } from '@tanstack/react-query';
import {
  fetchDatabaseHealth,
  fetchExecutiveOverview,
  fetchExecutiveTrends,
} from '../services/executive';
import {
  fetchRevenueByPlan,
  fetchRevenueByRegion,
  fetchRevenueGrowth,
  fetchRevenueMovements,
  fetchRevenueMrr,
  type RevenueFilters,
} from '../services/revenue';
import {
  fetchCustomerAcquisition,
  fetchCustomerHealth,
  fetchCustomerSegments,
  fetchCustomerSummary,
} from '../services/customers';
import {
  fetchRetentionChurn,
  fetchRetentionCohorts,
  fetchRetentionOverview,
} from '../services/retention';
import { fetchFeatureUsage, fetchSupportMetrics } from '../services/operations';
import { fetchDataQualityIssues, fetchDataQualitySummary } from '../services/dataQuality';
import type { CustomerHealthItem, DateFilter } from '../types/api';

async function fetchAllCustomerHealth(filters: {
  region?: string;
  channel?: string;
}): Promise<CustomerHealthItem[]> {
  const first = await fetchCustomerHealth({ ...filters, page: 1, page_size: 200 });
  const totalPages = first.pagination?.total_pages ?? 1;
  if (totalPages <= 1) {
    return first.items;
  }
  const rest = await Promise.all(
    Array.from({ length: totalPages - 1 }, (_, idx) =>
      fetchCustomerHealth({ ...filters, page: idx + 2, page_size: 200 })
    )
  );
  return [first, ...rest].flatMap((res) => res.items);
}

export function useDatabaseHealth() {
  return useQuery({
    queryKey: ['health', 'database'],
    queryFn: fetchDatabaseHealth,
    staleTime: 60 * 1000,
    refetchInterval: 30000,
    retry: 1,
  });
}

export function useExecutiveOverview(filters: DateFilter) {
  return useQuery({
    queryKey: ['executive', 'overview', filters],
    queryFn: () => fetchExecutiveOverview(filters),
  });
}

export function useExecutiveTrends(filters: DateFilter) {
  return useQuery({
    queryKey: ['executive', 'trends', filters],
    queryFn: () => fetchExecutiveTrends(filters),
  });
}

export function useRevenueMrr(filters: RevenueFilters) {
  return useQuery({
    queryKey: ['revenue', 'mrr', filters],
    queryFn: () => fetchRevenueMrr(filters),
  });
}

export function useRevenueGrowth(filters: DateFilter & { page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['revenue', 'growth', filters],
    queryFn: () => fetchRevenueGrowth(filters),
  });
}

export function useRevenueByPlan(
  filters: DateFilter & { plan?: string; page?: number; page_size?: number }
) {
  return useQuery({
    queryKey: ['revenue', 'by-plan', filters],
    queryFn: () => fetchRevenueByPlan(filters),
  });
}

export function useRevenueByRegion(
  filters: DateFilter & { region?: string; page?: number; page_size?: number }
) {
  return useQuery({
    queryKey: ['revenue', 'by-region', filters],
    queryFn: () => fetchRevenueByRegion(filters),
  });
}

export function useRevenueMovements(
  filters: DateFilter & { region?: string; channel?: string; page?: number; page_size?: number }
) {
  return useQuery({
    queryKey: ['revenue', 'movements', filters],
    queryFn: () => fetchRevenueMovements(filters),
  });
}

export function useCustomerSummary(filters: { region?: string; channel?: string }) {
  return useQuery({
    queryKey: ['customers', 'summary', filters],
    queryFn: () => fetchCustomerSummary(filters),
  });
}

export function useCustomerAcquisition(
  filters: DateFilter & { channel?: string; page?: number; page_size?: number }
) {
  return useQuery({
    queryKey: ['customers', 'acquisition', filters],
    queryFn: () => fetchCustomerAcquisition(filters),
  });
}

export function useCustomerSegments(filters: {
  plan?: string;
  region?: string;
  channel?: string;
  page?: number;
  page_size?: number;
}) {
  return useQuery({
    queryKey: ['customers', 'segments', filters],
    queryFn: () => fetchCustomerSegments(filters),
  });
}

export function useCustomerHealth(filters: {
  region?: string;
  channel?: string;
  risk_tier?: string;
  page?: number;
  page_size?: number;
}) {
  return useQuery({
    queryKey: ['customers', 'health', filters],
    queryFn: () => fetchCustomerHealth(filters),
  });
}

export function useAllCustomerHealth(filters: { region?: string; channel?: string }) {
  return useQuery({
    queryKey: ['customers', 'health-all', filters],
    queryFn: () => fetchAllCustomerHealth(filters),
  });
}

export function useRetentionOverview(filters: DateFilter & { page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['retention', 'overview', filters],
    queryFn: () => fetchRetentionOverview(filters),
  });
}

export function useRetentionCohorts(filters: DateFilter & { page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['retention', 'cohorts', filters],
    queryFn: () => fetchRetentionCohorts(filters),
  });
}

export function useRetentionChurn(filters: DateFilter & { page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['retention', 'churn', filters],
    queryFn: () => fetchRetentionChurn(filters),
  });
}

export function useSupportMetrics(
  filters: DateFilter & { priority?: string; page?: number; page_size?: number }
) {
  return useQuery({
    queryKey: ['operations', 'support', filters],
    queryFn: () => fetchSupportMetrics(filters),
  });
}

export function useFeatureUsage(filters: { is_beta?: boolean; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['operations', 'feature-usage', filters],
    queryFn: () => fetchFeatureUsage(filters),
  });
}

export function useDataQualitySummary() {
  return useQuery({
    queryKey: ['data-quality', 'summary'],
    queryFn: fetchDataQualitySummary,
  });
}

export function useDataQualityIssues(filters: { severity?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['data-quality', 'issues', filters],
    queryFn: () => fetchDataQualityIssues(filters),
  });
}
