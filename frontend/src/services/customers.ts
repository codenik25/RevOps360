import { apiClient, cleanParams } from './api';
import type {
  CustomerAcquisitionItem,
  CustomerHealthItem,
  CustomerSegmentItem,
  CustomerSummaryResponse,
  DateFilter,
  PaginatedResponse,
} from '../types/api';

export async function fetchCustomerSummary(
  filters: { region?: string; channel?: string } = {}
): Promise<CustomerSummaryResponse> {
  const { data } = await apiClient.get<CustomerSummaryResponse>('/customers/summary', {
    params: cleanParams({ ...filters }),
  });
  return data;
}

export async function fetchCustomerAcquisition(
  filters: DateFilter & { channel?: string; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<CustomerAcquisitionItem>> {
  const { data } = await apiClient.get<PaginatedResponse<CustomerAcquisitionItem>>(
    '/customers/acquisition',
    { params: cleanParams({ ...filters }) }
  );
  return data;
}

export async function fetchCustomerSegments(
  filters: { plan?: string; region?: string; channel?: string; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<CustomerSegmentItem>> {
  const { data } = await apiClient.get<PaginatedResponse<CustomerSegmentItem>>(
    '/customers/segments',
    { params: cleanParams({ ...filters }) }
  );
  return data;
}

export async function fetchCustomerHealth(
  filters: { region?: string; channel?: string; risk_tier?: string; page?: number; page_size?: number } = {}
): Promise<PaginatedResponse<CustomerHealthItem>> {
  const { data } = await apiClient.get<PaginatedResponse<CustomerHealthItem>>(
    '/customers/health',
    { params: cleanParams({ ...filters }) }
  );
  return data;
}
