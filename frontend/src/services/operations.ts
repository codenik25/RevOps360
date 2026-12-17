import { apiClient, cleanParams } from './api';
import type {
  DateFilter,
  FeatureUsageItem,
  PaginatedResponse,
  SupportTicketItem,
} from '../types/api';

export async function fetchSupportMetrics(
  filters: DateFilter & { priority?: string; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<SupportTicketItem>> {
  const { data } = await apiClient.get<PaginatedResponse<SupportTicketItem>>('/operations/support', {
    params: cleanParams({ ...filters }),
  });
  return data;
}

export async function fetchFeatureUsage(
  filters: { is_beta?: boolean; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<FeatureUsageItem>> {
  const { data } = await apiClient.get<PaginatedResponse<FeatureUsageItem>>(
    '/operations/feature-usage',
    { params: cleanParams({ ...filters }) }
  );
  return data;
}
