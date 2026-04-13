import React from 'react';

interface ColumnProps {
  title: string;
  children: React.ReactNode;
  className?: string;
}

export const Column: React.FC<ColumnProps> = ({ title, children, className = '' }) => (
  <div className={`bg-slate-900/70 border border-slate-700 rounded-xl p-3 flex flex-col ${className}`}>
    <h2 className="text-sm font-semibold mb-2 text-slate-200">{title}</h2>
    <div className="flex-1 space-y-2 overflow-auto">{children}</div>
  </div>
);

