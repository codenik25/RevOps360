import { apiClient, cleanParams } from './api';
import type {
  DatabaseHealthResponse,
  DateFilter,
  ExecutiveOverviewResponse,
  ExecutiveTrendsResponse,
  HealthStatusResponse,
} from '../types/api';

export async function fetchApiHealth(): Promise<HealthStatusResponse> {
  const { data } = await apiClient.get<HealthStatusResponse>('/health');
  return data;
}

export async function fetchDatabaseHealth(): Promise<DatabaseHealthResponse> {
  const { data } = await apiClient.get<DatabaseHealthResponse>('/health/database');
  return data;
}

export async function fetchExecutiveOverview(
  filters: DateFilter = {}
): Promise<ExecutiveOverviewResponse> {
  const { data } = await apiClient.get<ExecutiveOverviewResponse>('/executive/overview', {
    params: cleanParams({ ...filters }),
  });
  return data;
}

export async function fetchExecutiveTrends(
  filters: DateFilter = {}
): Promise<ExecutiveTrendsResponse> {
  const { data } = await apiClient.get<ExecutiveTrendsResponse>('/executive/trends', {
    params: cleanParams({ ...filters }),
  });
  return data;
}
