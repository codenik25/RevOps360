import React from 'react';

interface KpiCardProps {
  title: string;
  value: string;
  subtitle?: string;
  badge?: string;
  accent?: 'cyan' | 'blue' | 'violet' | 'emerald' | 'amber' | 'rose';
  icon?: React.ReactNode;
}

const ACCENT_CLASSES: Record<NonNullable<KpiCardProps['accent']>, string> = {
  cyan: 'border-t-cyan-400/70 text-cyan-400',
  blue: 'border-t-blue-400/70 text-blue-400',
  violet: 'border-t-violet-400/70 text-violet-400',
  emerald: 'border-t-emerald-400/70 text-emerald-400',
  amber: 'border-t-amber-400/70 text-amber-400',
  rose: 'border-t-rose-400/70 text-rose-400',
};

export const KpiCard: React.FC<KpiCardProps> = ({
  title,
  value,
  subtitle,
  badge,
  accent = 'cyan',
  icon,
}) => {
  const accentStyle = ACCENT_CLASSES[accent];
  return (
    <div
      className={`rounded-lg border border-[#1f2b42] border-t-2 ${accentStyle.split(' ')[0]} bg-[#131c2e] p-4 shadow-sm transition-colors hover:border-slate-700`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-400">{title}</span>
        {icon ? <span className={accentStyle.split(' ')[1]}>{icon}</span> : null}
      </div>
      <div className="mt-2 flex items-baseline justify-between gap-2">
        <span className="tabular-nums text-2xl font-semibold tracking-tight text-slate-100">
          {value}
        </span>
        {badge ? (
          <span className="rounded bg-slate-800/80 px-2 py-0.5 text-[11px] font-medium text-slate-300">
            {badge}
          </span>
        ) : null}
      </div>
      {subtitle ? <p className="mt-1.5 text-xs text-slate-400">{subtitle}</p> : null}
    </div>
  );
};
