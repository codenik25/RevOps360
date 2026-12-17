import { createContext, useContext } from 'react';

export interface GlobalDateContextValue {
  startDate: string;
  endDate: string;
  setStartDate: (val: string) => void;
  setEndDate: (val: string) => void;
  resetDates: () => void;
}

export const GlobalDateContext = createContext<GlobalDateContextValue | null>(null);

export function useGlobalDates(): GlobalDateContextValue {
  const ctx = useContext(GlobalDateContext);
  if (!ctx) {
    throw new Error('useGlobalDates must be used within GlobalDateProvider');
  }
  return ctx;
}
