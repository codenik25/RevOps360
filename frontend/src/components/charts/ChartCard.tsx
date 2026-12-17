import React from 'react';
import { ResponsiveContainer } from 'recharts';

interface ChartCardProps {
  title: string;
  subtitle?: string;
  height?: number;
  children: React.ReactElement;
}

export const ChartCard: React.FC<ChartCardProps> = ({
  title,
  subtitle,
  height = 280,
  children,
}) => (
  <section
    aria-label={subtitle ? `${title} — ${subtitle}` : title}
    className="rounded-lg border border-[#1f2b42] bg-[#131c2e] p-4 shadow-sm"
  >
    <div className="mb-3 flex flex-col gap-0.5">
      <h3 className="text-sm font-semibold text-slate-100">{title}</h3>
      {subtitle ? <p className="text-xs text-slate-400">{subtitle}</p> : null}
    </div>
    <div className="w-full min-w-0" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        {children}
      </ResponsiveContainer>
    </div>
  </section>
);
