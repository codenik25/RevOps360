import { apiClient, cleanParams } from './api';
import type {
  ChurnResponse,
  CohortRetentionItem,
  DateFilter,
  PaginatedResponse,
  RetentionOverviewItem,
} from '../types/api';

export async function fetchRetentionOverview(
  filters: DateFilter & { page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<RetentionOverviewItem>> {
  const { data } = await apiClient.get<PaginatedResponse<RetentionOverviewItem>>(
    '/retention/overview',
    { params: cleanParams({ ...filters }) }
  );
  return data;
}

export async function fetchRetentionCohorts(
  filters: DateFilter & { page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<CohortRetentionItem>> {
  const { data } = await apiClient.get<PaginatedResponse<CohortRetentionItem>>(
    '/retention/cohorts',
    { params: cleanParams({ ...filters }) }
  );
  return data;
}

export async function fetchRetentionChurn(
  filters: DateFilter & { page?: number; page_size?: number } = {}
): Promise<ChurnResponse> {
  const { data } = await apiClient.get<ChurnResponse>('/retention/churn', {
    params: cleanParams({ ...filters }),
  });
  return data;
}
