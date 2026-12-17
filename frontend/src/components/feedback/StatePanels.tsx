import React from 'react';
import { AlertTriangle, Database, RefreshCw } from 'lucide-react';
import { extractApiError } from '../../services/api';

export const LoadingSkeleton: React.FC<{ cards?: number; rows?: number }> = ({
  cards = 4,
  rows = 2,
}) => (
  <div className="space-y-4" role="status" aria-label="Loading analytics data">
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      {Array.from({ length: cards }).map((_, i) => (
        <div
          key={i}
          className="h-24 animate-pulse rounded-lg border border-[#1f2b42] bg-[#131c2e]"
        />
      ))}
    </div>
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-64 animate-pulse rounded-lg border border-[#1f2b42] bg-[#131c2e]"
        />
      ))}
    </div>
  </div>
);

export const ErrorBanner: React.FC<{ error: unknown; onRetry?: () => void }> = ({
  error,
  onRetry,
}) => (
  <div
    role="alert"
    className="flex flex-col justify-between gap-3 rounded-lg border border-rose-500/40 bg-rose-950/30 p-4 text-rose-200 sm:flex-row sm:items-center"
  >
    <div className="flex items-start gap-3">
      <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
      <div>
        <h3 className="text-sm font-semibold text-rose-100">Analytics Request Failed</h3>
        <p className="mt-0.5 text-xs text-rose-200/90">{extractApiError(error)}</p>
      </div>
    </div>
    {onRetry ? (
      <button
        type="button"
        onClick={onRetry}
        className="inline-flex items-center gap-1.5 rounded-md border border-rose-500/40 bg-rose-900/40 px-3 py-1.5 text-xs font-medium text-rose-100 hover:bg-rose-900/70"
      >
        <RefreshCw className="h-3.5 w-3.5" />
        Retry
      </button>
    ) : null}
  </div>
);

export const EmptyState: React.FC<{ title?: string; message: string }> = ({
  title = 'No matching records',
  message,
}) => (
  <div className="flex flex-col items-center justify-center rounded-lg border border-[#1f2b42] bg-[#131c2e] px-6 py-10 text-center">
    <Database className="h-7 w-7 text-slate-500" />
    <h3 className="mt-3 text-sm font-semibold text-slate-200">{title}</h3>
    <p className="mt-1 max-w-md text-xs text-slate-400">{message}</p>
  </div>
);

export const SyntheticNoticeBanner: React.FC<{ text: string; tone?: 'info' | 'warning' }> = ({
  text,
  tone = 'info',
}) => {
  const styles =
    tone === 'warning'
      ? 'border-amber-500/35 bg-amber-950/25 text-amber-200'
      : 'border-cyan-500/25 bg-cyan-950/20 text-cyan-200';
  return (
    <div className={`rounded-md border px-3.5 py-2 text-xs ${styles}`}>
      <span className="font-semibold uppercase tracking-wide">Synthetic Dataset Notice: </span>
      {text}
    </div>
  );
};
