import React from 'react';

interface ExplainProps {
  children: React.ReactNode;
}

export const Explain: React.FC<ExplainProps> = ({ children }) => (
  <p className="text-[11px] text-slate-400 mt-2 leading-relaxed">{children}</p>
);

