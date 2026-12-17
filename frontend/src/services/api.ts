import axios, { AxiosError } from 'axios';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    Accept: 'application/json',
  },
});

export function extractApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const err = error as AxiosError<{ error?: { message?: string }; detail?: string }>;
    const msg = err.response?.data?.error?.message || err.response?.data?.detail;
    if (msg) return msg;
    if (err.code === 'ERR_NETWORK') {
      return 'Unable to reach RevOps360 FastAPI backend. Ensure uvicorn is running.';
    }
    return err.message;
  }
  if (error instanceof Error) return error.message;
  return 'Unexpected analytics request failure.';
}

export function cleanParams(
  params: Record<string, string | number | boolean | undefined | null>
): Record<string, string | number | boolean> {
  const cleaned: Record<string, string | number | boolean> = {};
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== null && val !== '') {
      cleaned[key] = val;
    }
  }
  return cleaned;
}
