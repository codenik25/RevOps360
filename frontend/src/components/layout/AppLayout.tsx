import React, { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Layers,
  LayoutDashboard,
  Menu,
  RefreshCw,
  ShieldAlert,
  TrendingUp,
  Users,
  X,
} from 'lucide-react';
import { useDatabaseHealth } from '../../hooks/useRevOpsQueries';

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
}

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Executive Overview', icon: <LayoutDashboard className="h-4 w-4" /> },
  { to: '/revenue', label: 'Revenue Intelligence', icon: <TrendingUp className="h-4 w-4" /> },
  { to: '/customers', label: 'Customer Intelligence', icon: <Users className="h-4 w-4" /> },
  { to: '/retention', label: 'Retention Analytics', icon: <BarChart3 className="h-4 w-4" /> },
  { to: '/operations', label: 'Product & Support', icon: <Activity className="h-4 w-4" /> },
  { to: '/data-quality', label: 'Data Quality', icon: <ShieldAlert className="h-4 w-4" /> },
];

const PAGE_TITLES: Record<string, { title: string; subtitle: string }> = {
  '/': {
    title: 'Executive Overview',
    subtitle: 'Governed recurring revenue, retention, and unit-scale scorecard',
  },
  '/revenue': {
    title: 'Revenue Intelligence',
    subtitle: 'MRR/ARR growth, waterfall movements, plan tiers, and regional performance',
  },
  '/customers': {
    title: 'Customer Intelligence',
    subtitle: 'Paying base, acquisition proxy, segmentation, CLV, and heuristic health index',
  },
  '/retention': {
    title: 'Retention Analytics',
    subtitle: 'NRR, GRR, cohort matrix, and separated account vs. subscription churn',
  },
  '/operations': {
    title: 'Product & Support',
    subtitle: 'Feature adoption, error telemetry, support SLAs, and unimputed CSAT',
  },
  '/data-quality': {
    title: 'Data Quality & Limitations',
    subtitle: 'Audit findings, synthetic dataset artifacts, and pending data dependencies',
  },
};

export const AppLayout: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const { data: dbHealth, isLoading: healthLoading, isError: healthError, refetch } = useDatabaseHealth();

  const headerMeta = PAGE_TITLES[location.pathname] ?? PAGE_TITLES['/'];

  const renderLinks = (isCollapsed: boolean) => (
    <nav className="flex-1 space-y-1 px-2 py-4" aria-label="Primary Navigation">
      {NAV_ITEMS.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.to === '/'}
          onClick={() => setMobileOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              isActive
                ? 'border border-cyan-500/30 bg-cyan-500/10 text-cyan-300'
                : 'border border-transparent text-slate-400 hover:bg-[#131c2e] hover:text-slate-100'
            }`
          }
          title={isCollapsed ? item.label : undefined}
        >
          <span className="shrink-0">{item.icon}</span>
          {!isCollapsed ? <span className="truncate">{item.label}</span> : null}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-[#090d16] text-slate-100">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden flex-col border-r border-[#1f2b42] bg-[#0f1624] transition-all duration-150 lg:flex ${
          collapsed ? 'w-16' : 'w-60'
        }`}
      >
        <div className="flex h-14 items-center justify-between border-b border-[#1f2b42] px-3">
          {!collapsed ? (
            <div className="flex items-center gap-2">
              <div className="flex h-7 w-7 items-center justify-center rounded-md bg-cyan-500/15 text-cyan-400">
                <Layers className="h-4 w-4" />
              </div>
              <div>
                <div className="text-sm font-bold tracking-tight text-slate-100">RevOps360</div>
                <div className="text-[10px] uppercase tracking-wider text-slate-400">
                  Analytics BI
                </div>
              </div>
            </div>
          ) : (
            <div className="mx-auto flex h-7 w-7 items-center justify-center rounded-md bg-cyan-500/15 text-cyan-400">
              <Layers className="h-4 w-4" />
            </div>
          )}
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="rounded p-1 text-slate-400 hover:bg-[#131c2e] hover:text-slate-100"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>
        {renderLinks(collapsed)}
        {!collapsed ? (
          <div className="border-t border-[#1f2b42] p-3 text-[11px] text-slate-400">
            <div>
              Source: PostgreSQL 16 ({dbHealth?.database_name ?? 'revops360'} ·{' '}
              {dbHealth?.marts_table_count ?? 11} tables)
            </div>
            <div className="mt-0.5 text-amber-400/80">Synthetic Dataset (2023–2024)</div>
          </div>
        ) : null}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-50 flex w-64 flex-col border-r border-[#1f2b42] bg-[#0f1624]">
            <div className="flex h-14 items-center justify-between border-b border-[#1f2b42] px-4">
              <span className="text-sm font-bold text-slate-100">RevOps360</span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="rounded p-1 text-slate-400 hover:text-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            {renderLinks(false)}
          </aside>
        </div>
      ) : null}

      {/* Main Content Shell */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between gap-4 border-b border-[#1f2b42] bg-[#090d16]/95 px-4 backdrop-blur-sm lg:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="rounded border border-[#1f2b42] bg-[#0f1624] p-1.5 text-slate-300 lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-base font-semibold text-slate-100">
                {headerMeta.title}
              </h1>
              <p className="hidden truncate text-xs text-slate-400 sm:block">
                {headerMeta.subtitle}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => refetch()}
              title={
                dbHealth
                  ? `Connected to ${dbHealth.database_name}: ${dbHealth.marts_view_count} views, ${dbHealth.marts_table_count} tables`
                  : 'Verify API & PostgreSQL health'
              }
              aria-label="Verify API and PostgreSQL health"
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${
                healthError
                  ? 'border-rose-500/40 bg-rose-950/40 text-rose-300'
                  : healthLoading
                    ? 'border-slate-700 bg-[#131c2e] text-slate-400'
                    : 'border-emerald-500/35 bg-emerald-950/30 text-emerald-300'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  healthError
                    ? 'bg-rose-400'
                    : healthLoading
                      ? 'bg-slate-400'
                      : 'bg-emerald-400'
                }`}
              />
              <span className="hidden sm:inline">
                {healthError
                  ? 'API Offline'
                  : healthLoading
                    ? 'Checking API...'
                    : `API Connected · ${dbHealth?.marts_view_count ?? 19} Views`}
              </span>
              <span className="sm:hidden">{healthError ? 'Offline' : 'Live'}</span>
              <RefreshCw className="h-3 w-3 opacity-70" />
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
