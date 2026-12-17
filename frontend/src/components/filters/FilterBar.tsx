import React, { useEffect, useState } from 'react';
import { RotateCcw } from 'lucide-react';

function isValidFilterDate(val: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(val)) return false;
  const year = Number(val.slice(0, 4));
  return year >= 2000 && year <= 2030;
}

export interface SelectOption {
  label: string;
  value: string;
}

interface FilterBarProps {
  startDate?: string;
  endDate?: string;
  onStartDateChange?: (val: string) => void;
  onEndDateChange?: (val: string) => void;
  showDates?: boolean;
  selects?: Array<{
    id: string;
    label: string;
    value: string;
    options: SelectOption[];
    onChange: (val: string) => void;
  }>;
  onReset?: () => void;
}

export const FilterBar: React.FC<FilterBarProps> = ({
  startDate = '',
  endDate = '',
  onStartDateChange,
  onEndDateChange,
  showDates = true,
  selects = [],
  onReset,
}) => {
  const [draftStart, setDraftStart] = useState(startDate);
  const [draftEnd, setDraftEnd] = useState(endDate);

  useEffect(() => {
    setDraftStart(startDate);
  }, [startDate]);

  useEffect(() => {
    setDraftEnd(endDate);
  }, [endDate]);

  const handleStartChange = (val: string) => {
    setDraftStart(val);
    if (!onStartDateChange || !isValidFilterDate(val)) return;
    if (isValidFilterDate(draftEnd) && val > draftEnd) return;
    onStartDateChange(val);
  };

  const handleEndChange = (val: string) => {
    setDraftEnd(val);
    if (!onEndDateChange || !isValidFilterDate(val)) return;
    if (isValidFilterDate(draftStart) && val < draftStart) return;
    onEndDateChange(val);
  };

  return (
    <div className="flex flex-wrap items-end gap-3 rounded-lg border border-[#1f2b42] bg-[#0f1624] p-3">
      {showDates && onStartDateChange && onEndDateChange ? (
        <>
          <div className="flex flex-col gap-1">
            <label htmlFor="filter-start-date" className="text-[11px] font-medium uppercase text-slate-400">
              Start Date
            </label>
            <input
              id="filter-start-date"
              type="date"
              value={draftStart}
              min="2020-01-01"
              max="2025-12-31"
              onChange={(e) => handleStartChange(e.target.value)}
              className="rounded border border-[#1f2b42] bg-[#131c2e] px-2.5 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label htmlFor="filter-end-date" className="text-[11px] font-medium uppercase text-slate-400">
              End Date
            </label>
            <input
              id="filter-end-date"
              type="date"
              value={draftEnd}
              min="2020-01-01"
              max="2025-12-31"
              onChange={(e) => handleEndChange(e.target.value)}
              className="rounded border border-[#1f2b42] bg-[#131c2e] px-2.5 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
            />
          </div>
        </>
      ) : null}

    {selects.map((sel) => (
      <div key={sel.id} className="flex flex-col gap-1">
        <label htmlFor={sel.id} className="text-[11px] font-medium uppercase text-slate-400">
          {sel.label}
        </label>
        <select
          id={sel.id}
          value={sel.value}
          onChange={(e) => sel.onChange(e.target.value)}
          className="rounded border border-[#1f2b42] bg-[#131c2e] px-2.5 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
        >
          {sel.options.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>
    ))}

    {onReset ? (
      <button
        type="button"
        onClick={onReset}
        className="inline-flex items-center gap-1.5 rounded border border-[#1f2b42] bg-[#131c2e] px-3 py-1.5 text-xs font-medium text-slate-300 hover:border-cyan-400/50 hover:text-cyan-300"
      >
        <RotateCcw className="h-3.5 w-3.5" />
        Reset
      </button>
    ) : null}
    </div>
  );
};
