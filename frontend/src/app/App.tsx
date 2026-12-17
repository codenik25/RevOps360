import React, { Suspense, lazy } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { GlobalDateProvider } from './FilterContext';
import { AppLayout } from '../components/layout/AppLayout';
import { LoadingSkeleton } from '../components/feedback/StatePanels';

const ExecutiveOverview = lazy(() =>
  import('../pages/ExecutiveOverview').then((m) => ({ default: m.ExecutiveOverview }))
);
const RevenueIntelligence = lazy(() =>
  import('../pages/RevenueIntelligence').then((m) => ({ default: m.RevenueIntelligence }))
);
const CustomerIntelligence = lazy(() =>
  import('../pages/CustomerIntelligence').then((m) => ({ default: m.CustomerIntelligence }))
);
const RetentionAnalytics = lazy(() =>
  import('../pages/RetentionAnalytics').then((m) => ({ default: m.RetentionAnalytics }))
);
const ProductSupport = lazy(() =>
  import('../pages/ProductSupport').then((m) => ({ default: m.ProductSupport }))
);
const DataQuality = lazy(() =>
  import('../pages/DataQuality').then((m) => ({ default: m.DataQuality }))
);

const defaultQueryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60 * 1000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export const AppRoutes: React.FC = () => (
  <GlobalDateProvider>
    <Suspense fallback={<LoadingSkeleton cards={4} rows={2} />}>
      <Routes>
        <Route path="/" element={<AppLayout />}>
          <Route index element={<ExecutiveOverview />} />
          <Route path="revenue" element={<RevenueIntelligence />} />
          <Route path="customers" element={<CustomerIntelligence />} />
          <Route path="retention" element={<RetentionAnalytics />} />
          <Route path="operations" element={<ProductSupport />} />
          <Route path="data-quality" element={<DataQuality />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </Suspense>
  </GlobalDateProvider>
);

export const App: React.FC<{ queryClient?: QueryClient }> = ({
  queryClient = defaultQueryClient,
}) => (
  <QueryClientProvider client={queryClient}>
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AppRoutes />
    </BrowserRouter>
  </QueryClientProvider>
);

export default App;
