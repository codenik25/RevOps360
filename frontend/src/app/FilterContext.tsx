import React, { useState } from 'react';
import { GlobalDateContext } from '../hooks/useGlobalDates';

export const GlobalDateProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [startDate, setStartDate] = useState<string>('2023-01-01');
  const [endDate, setEndDate] = useState<string>('2024-12-31');

  const resetDates = () => {
    setStartDate('2023-01-01');
    setEndDate('2024-12-31');
  };

  return (
    <GlobalDateContext.Provider
      value={{ startDate, endDate, setStartDate, setEndDate, resetDates }}
    >
      {children}
    </GlobalDateContext.Provider>
  );
};
