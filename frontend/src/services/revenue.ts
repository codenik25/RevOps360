import { apiClient, cleanParams } from './api';
import type {
  DateFilter,
  MrrPoint,
  PaginatedResponse,
  PlanRevenueItem,
  RegionRevenueItem,
  RevenueGrowthPoint,
  RevenueMovementItem,
} from '../types/api';

export interface RevenueFilters extends DateFilter {
  plan?: string;
  region?: string;
  channel?: string;
  page?: number;
  page_size?: number;
}

export async function fetchRevenueMrr(
  filters: RevenueFilters = {}
): Promise<PaginatedResponse<MrrPoint>> {
  const { data } = await apiClient.get<PaginatedResponse<MrrPoint>>('/revenue/mrr', {
    params: cleanParams({ ...filters }),
  });
  return data;
}

export async function fetchRevenueGrowth(
  filters: DateFilter & { page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<RevenueGrowthPoint>> {
  const { data } = await apiClient.get<PaginatedResponse<RevenueGrowthPoint>>('/revenue/growth', {
    params: cleanParams({ ...filters }),
  });
  return data;
}

export async function fetchRevenueByPlan(
  filters: DateFilter & { plan?: string; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<PlanRevenueItem>> {
  const { data } = await apiClient.get<PaginatedResponse<PlanRevenueItem>>('/revenue/by-plan', {
    params: cleanParams({ ...filters }),
  });
  return data;
}

export async function fetchRevenueByRegion(
  filters: DateFilter & { region?: string; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<RegionRevenueItem>> {
  const { data } = await apiClient.get<PaginatedResponse<RegionRevenueItem>>('/revenue/by-region', {
    params: cleanParams({ ...filters }),
  });
  return data;
}

export async function fetchRevenueMovements(
  filters: DateFilter & { region?: string; channel?: string; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<RevenueMovementItem>> {
  const { data } = await apiClient.get<PaginatedResponse<RevenueMovementItem>>('/revenue/movements', {
    params: cleanParams({ ...filters }),
  });
  return data;
}
