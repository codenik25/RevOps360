import { apiClient, cleanParams } from './api';
import type {
  DataQualityIssueItem,
  DataQualitySummaryResponse,
  PaginatedResponse,
} from '../types/api';

export async function fetchDataQualitySummary(): Promise<DataQualitySummaryResponse> {
  const { data } = await apiClient.get<DataQualitySummaryResponse>('/data-quality/summary');
  return data;
}

export async function fetchDataQualityIssues(
  filters: { severity?: string; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<DataQualityIssueItem>> {
  const { data } = await apiClient.get<PaginatedResponse<DataQualityIssueItem>>(
    '/data-quality/issues',
    { params: cleanParams({ ...filters }) }
  );
  return data;
}
